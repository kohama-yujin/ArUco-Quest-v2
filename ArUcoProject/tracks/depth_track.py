import threading

import cv2
import numpy as np
from aiortc.mediastreams import VideoStreamTrack
from av import VideoFrame

from config import DEBUG_DEPTH, IS_DEBUG_DEPTH, IS_DEPTH_VIEWER, MAX_DEPTH
from utils.logger import Log, log


def depth_viewer(grabber, is_left_eye, max_depth, is_debug_depth, debug_depth):
    while grabber.running:
        with grabber.lock:
            depth_np = grabber.depth_left_np if is_left_eye else grabber.depth_right_np

        if depth_np is None or depth_np.size == 0:
            continue

        depth_u16 = np.clip(depth_np / max_depth * 65535, 0, 65535).astype(np.uint16)
        depth_decode8 = depth_u16 / 65535.0 * max_depth

        if is_debug_depth:
            depth_mask1 = depth_decode8 == 0.0
            depth_decode8[depth_mask1] = 1
            depth_mask2 = depth_decode8 < debug_depth
            depth_decode8[depth_mask2] = 0

        cv2.imshow("Depth Left" if is_left_eye else "Depth Right", depth_decode8)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            log("The depth viewer will close since the q key was pressed.", Log.RED)
            break

    cv2.destroyAllWindows()


class DepthTrack(VideoStreamTrack):
    def __init__(self, grabber, is_left_eye=True):
        super().__init__()
        self.grabber = grabber
        self.is_left_eye = is_left_eye
        self.max_depth = MAX_DEPTH
        self.is_debug_depth = IS_DEBUG_DEPTH
        self.debug_depth = DEBUG_DEPTH

        if IS_DEPTH_VIEWER:
            viewer_thread = threading.Thread(
                target=depth_viewer,
                args=(self.grabber, self.is_left_eye, self.max_depth, self.is_debug_depth, self.debug_depth),
                daemon=True,
            )
            viewer_thread.start()

    async def recv(self):
        pts, time_base = await self.next_timestamp()

        with self.grabber.lock:
            depth_np = self.grabber.depth_left_np if self.is_left_eye else self.grabber.depth_right_np

        if depth_np is None:
            h, w = 720, 1280
            depth_np = np.full((h, w), self.max_depth, dtype=np.float32)

        if self.is_debug_depth:
            const_u16 = int(np.clip(self.debug_depth / self.max_depth * 65535, 0, 65535))
            h, w = depth_np.shape
            depth_u16 = np.full((h, w), const_u16, dtype=np.uint16)
        else:
            depth_u16 = np.clip(depth_np / self.max_depth * 65535, 0, 65535).astype(np.uint16)
            h, w = depth_u16.shape

        high = (depth_u16 >> 8).astype(np.uint8)
        low = (depth_u16 & 0xFF).astype(np.uint8)
        depth_frame = VideoFrame(w, h, format="yuv444p")
        depth_frame.planes[0].update(high)
        depth_frame.planes[1].update(low)
        depth_frame.planes[2].update(np.full((h, w), 128, np.uint8))
        depth_frame.pts = pts
        depth_frame.time_base = time_base
        return depth_frame
