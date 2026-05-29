import asyncio

import websockets

from capture.zed_grabber import ZEDGrabber
from shared.queues import SharedQueues
from utils.logger import Log, log
from webrtc.channels import register_channels
from webrtc.peer import create_peer_with_tracks
from webrtc.rtc_config import RTC_CONFIG
from webrtc.signaling import register_local_candidate_forwarding, send_offer, wait_for_answer


class WebRTCSender:
    def __init__(self, host="0.0.0.0", port=8080):
        self.host = host
        self.port = port
        self.queues = SharedQueues()
        self.loop = asyncio.get_running_loop()

    async def handler(self, ws):
        self.grabber = ZEDGrabber(self.queues.fov_queue)
        pc = create_peer_with_tracks(RTC_CONFIG, self.grabber, self.queues)
        register_local_candidate_forwarding(pc, ws, self.loop)
        register_channels(pc, self.queues, self.grabber)
        await send_offer(ws, pc)
        await wait_for_answer(ws, pc)
        await asyncio.Future()

    async def start(self):
        async with websockets.serve(self.handler, self.host, self.port):
            log("Launch the signaling server...", Log.BLUE)
            await asyncio.Future()
