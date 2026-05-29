import pyzed.sl as sl
import threading
import time
import numpy as np
import cv2
from config import CoordinateUnit, COORDINATES_UNIT, MAX_DEPTH, IS_STEREOSCOPIC
from utils.logger import Log, log
from numba import njit

UNIT_MAP = {
    CoordinateUnit.METERS: sl.UNIT.METER,
    CoordinateUnit.CENTIMETERS: sl.UNIT.CENTIMETER,
    CoordinateUnit.MILLIMETERS: sl.UNIT.MILLIMETER,
}

class ZEDGrabber:

    @staticmethod
    @njit
    def warp(disparity_l, h, w):
        disparity_r = np.zeros((h, w), dtype=np.float32)

        for y in range(h):
            for x in range(w):
                d = disparity_l[y, x]
                if d > 0:
                    x_r = int(x - d)
                    if 0 <= x_r < w:
                        if d > disparity_r[y, x_r]:
                            disparity_r[y, x_r] = d
        return disparity_r


    def __init__(self, fov_queue):
        self.fov_queue = fov_queue
        self.lock = threading.Lock()
        self.init_event = threading.Event()
        self.running = True

        # ZEDカメラの初期化
        self.zed = sl.Camera()
        init_params = sl.InitParameters(
            camera_resolution = sl.RESOLUTION.HD720,
            camera_fps = 30,
            depth_mode = sl.DEPTH_MODE.NEURAL_PLUS,
            enable_right_side_measure = IS_STEREOSCOPIC,
            coordinate_units = UNIT_MAP[COORDINATES_UNIT],
            depth_maximum_distance = 10
        )

        # カメラ起動
        status = self.zed.open(init_params)
        if status != sl.ERROR_CODE.SUCCESS:
            log(f"The camera did not open: {status}", Log.RED)
            exit()

        # カメラの視野角を取得
        self.cam_info = self.zed.get_camera_information()
        cam_config = self.cam_info.camera_configuration
        left_cam_params = cam_config.calibration_parameters.left_cam
        self.f = left_cam_params.fx
        self.vfov = left_cam_params.v_fov
        self.hfov = left_cam_params.h_fov
        self.baseline = cam_config.calibration_parameters.get_camera_baseline()

        # キューへ格納
        if self.fov_queue.qsize() == self.fov_queue.maxsize:
            self.fov_queue.get_nowait() # 古いデータを捨てる
        self.fov_queue.put_nowait(self.vfov)

        self.image_left = sl.Mat()
        self.depth_left = sl.Mat()
        self.bgr_left_np = None
        self.depth_left_np = None

        if IS_STEREOSCOPIC:
            self.image_right = sl.Mat()
            self.bgr_right_np = None
            self.depth_right_np = None

        res = cam_config.resolution
        self.w, self.h = res.width, res.height
        
        # 視差マップの再構成のためのワープ関数を事前コンパイル
        # 初回の呼び出しは時間がかかるため、ここでダミーの配列を渡してコンパイルしておく
        dummy = np.zeros((self.h, self.w), dtype=np.float32)
        ZEDGrabber.warp(dummy, self.h, self.w)

        self.runtime_parameters = sl.RuntimeParameters()
        self.runtime_parameters.enable_fill_mode = False # テストスクリプトの設定に合わせる

        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

        # 初期化完了を通知
        self.init_event.set()


    def close(self):
        self.running = False
        self.thread.join()
        self.zed.close()
        log(f"The camera will close.", Log.RED)


    def loop(self):
        f_baseline = self.f * self.baseline

        while self.running:
            if self.zed.grab(self.runtime_parameters) == sl.ERROR_CODE.SUCCESS:
                self.zed.retrieve_image(self.image_left, sl.VIEW.LEFT)
                self.zed.retrieve_measure(self.depth_left, sl.MEASURE.DEPTH)
                raw_bgr_l = self.image_left.get_data().copy()
                raw_depth_l = self.depth_left.get_data().copy()

                # 欠損値を max_depth に置換
                depth_clean_l = np.nan_to_num(
                    raw_depth_l, 
                    nan=MAX_DEPTH, 
                    posinf=MAX_DEPTH, 
                    neginf=MAX_DEPTH
                )
                
                if IS_STEREOSCOPIC:
                    self.zed.retrieve_image(self.image_right, sl.VIEW.RIGHT)
                    raw_bgr_r = self.image_right.get_data().copy()
                    
                    # 視差の計算 (0.1m未満をクリップしてゼロ除算防止)
                    depth_clipped_l = np.maximum(depth_clean_l, 0.1)
                    disparity_l = (f_baseline / depth_clipped_l).astype(np.float32)

                    disparity_r = ZEDGrabber.warp(disparity_l, self.h, self.w)

                    # メディアンフィルタ
                    disparity_r = cv2.medianBlur(disparity_r, 3)

                    # 視差の逆変換
                    depth_r = np.full((self.h, self.w), MAX_DEPTH, dtype=np.float32)
                    valid = disparity_r > 0
                    depth_r[valid] = f_baseline / disparity_r[valid]

                with self.lock:
                    self.bgr_left_np = raw_bgr_l
                    self.depth_left_np = depth_clean_l

                    if IS_STEREOSCOPIC:
                        self.bgr_right_np = raw_bgr_r
                        self.depth_right_np = depth_r

            time.sleep(0.001)
