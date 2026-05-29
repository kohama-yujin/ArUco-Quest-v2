import cv2
import numpy as np
from aiortc.mediastreams import VideoStreamTrack
from av import VideoFrame
from cv2 import aruco
from scipy.spatial.transform import Rotation as R_scipy

from config import MARKER_CONFIG, MARKER_SIZE, MAX_DEPTH


class RGBTrack(VideoStreamTrack):
    def __init__(self, grabber, queues, is_left_eye):
        super().__init__()
        self.grabber = grabber
        self.is_left_eye = is_left_eye
        self.pose_queue = queues.pose_queue
        self.max_depth = MAX_DEPTH

        cam_config = self.grabber.cam_info.camera_configuration
        left_cam_params = cam_config.calibration_parameters.left_cam
        resolution = cam_config.resolution
        width = resolution.width
        height = resolution.height
        self.f = left_cam_params.fx
        self.cx = width / 2.0
        self.cy = height / 2.0

        self.A = np.array([[self.f, 0.0, self.cx], [0.0, self.f, self.cy], [0.0, 0.0, 1.0]], dtype="double")
        self.dist_coeff = np.zeros((4, 1))
        self.aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
        self.aruco_parameters = aruco.DetectorParameters()

        self.marker_world_corners = {}
        half_size = MARKER_SIZE / 2.0
        local_corners = np.array(
            [[-half_size, half_size, 0.0], [half_size, half_size, 0.0], [half_size, -half_size, 0.0], [-half_size, -half_size, 0.0]],
            dtype=np.float32,
        )
        for marker_id, center in MARKER_CONFIG.items():
            center_np = np.array(center, dtype=np.float32)
            self.marker_world_corners[marker_id] = local_corners + center_np

        self.ids = None
        self.R_c2w_unity = np.eye(3)
        self.t_c2w_unity = np.zeros((3, 1), dtype=np.float32)

    async def recv(self):
        pts, time_base = await self.next_timestamp()
        with self.grabber.lock:
            if self.is_left_eye:
                bgr_np = self.grabber.bgr_left_np
            else:
                bgr_np = self.grabber.bgr_right_np
        if bgr_np is None:
            h = getattr(self.grabber, "h", 720)
            w = getattr(self.grabber, "w", 1280)
            bgr_np = np.zeros((h, w, 3), dtype=np.uint8)
        elif bgr_np.size == 0:
            h = getattr(self.grabber, "h", 720)
            w = getattr(self.grabber, "w", 1280)
            bgr_np = np.zeros((h, w, 3), dtype=np.uint8)

        frame_rgb = cv2.cvtColor(bgr_np, cv2.COLOR_BGR2RGB)
        if self.is_left_eye:
            frame_rgb = self.compute_camera_pose(frame_rgb)

        frame = VideoFrame.from_ndarray(frame_rgb, format="rgb24")
        frame.pts = pts
        frame.time_base = time_base
        return frame

    def compute_camera_pose(self, frame):
        corners, self.ids, _ = aruco.detectMarkers(frame, self.aruco_dict, parameters=self.aruco_parameters)
        frame = aruco.drawDetectedMarkers(frame, corners, self.ids)
        if self.ids is None or len(self.ids) == 0:
            return frame

        object_points_list = []
        image_points_list = []
        for i, marker_id in enumerate(self.ids.flatten()):
            if marker_id in self.marker_world_corners:
                object_points_list.append(self.marker_world_corners[marker_id])
                image_points_list.append(corners[i][0])
        if not object_points_list:
            return frame

        object_points = np.vstack(object_points_list)
        image_points = np.vstack(image_points_list)
        _, vec_R, t_w2c_cv = cv2.solvePnP(object_points, image_points, self.A, self.dist_coeff, flags=cv2.SOLVEPNP_IPPE)
        R_w2c_cv = cv2.Rodrigues(vec_R)[0]

        R_cv2unity = np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, 1.0]])
        R_w2c_unity = np.dot(R_cv2unity, R_w2c_cv)
        t_w2c_unity = np.dot(R_cv2unity, t_w2c_cv)
        R_c2w_rpy = R_w2c_unity.T
        t_c2w_rpy = -R_c2w_rpy @ t_w2c_unity
        R_rpy2unity = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [-1.0, 0.0, 0.0]])
        self.R_c2w_unity = R_rpy2unity @ R_c2w_rpy
        self.t_c2w_unity = R_rpy2unity @ t_c2w_rpy

        q_c2w_unity = R_scipy.from_matrix(self.R_c2w_unity).as_quat()
        t_local_offset = np.array([self.grabber.baseline / 2.0, 0.0, 0.0])
        t_world_offset = self.R_c2w_unity @ t_local_offset
        t_center_unity = self.t_c2w_unity.flatten() + t_world_offset
        pose_dict = {"trans": t_center_unity.tolist(), "quat": q_c2w_unity.tolist()}
        if self.pose_queue.qsize() == self.pose_queue.maxsize:
            self.pose_queue.get_nowait()
        self.pose_queue.put_nowait(pose_dict)
        return frame
