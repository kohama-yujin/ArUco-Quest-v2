import asyncio


class SharedQueues:
    def __init__(self):
        self.fov_queue = asyncio.Queue(1)
        self.pose_queue = asyncio.Queue(1)
