import asyncio
import json

from config import DEBUG_DEPTH, IS_DEBUG_DEPTH, IS_STEREOSCOPIC, MAX_DEPTH
from shared.generated.protocol_constants import DataChannelTypes, MessageTypes
from transport.pose_sender import send_pose_data
from utils.logger import Log, log


def register_channels(pc, queues, grabber):
    data_channel = pc.createDataChannel(DataChannelTypes.DATA, ordered=True, maxRetransmits=0)
    control_channel = pc.createDataChannel(DataChannelTypes.CAMERA_CONTROL, ordered=True, maxRetransmits=0)

    @data_channel.on("open")
    async def on_data_open():
        log("DataChannel opened.", Log.GREEN)
        await asyncio.sleep(0.1)
        try:
            v_fov = queues.fov_queue.get_nowait()
        except Exception:
            log("FOV queue empty on data channel open.", Log.RED)
            return

        data_channel.send(json.dumps({"type": MessageTypes.FOV_UPDATE, "vFov": v_fov}))
        data_channel.send(json.dumps({"type": MessageTypes.MAX_DEPTH_METERS, "maxDepth": MAX_DEPTH}))
        data_channel.send(json.dumps({"type": MessageTypes.IS_STEREOSCOPIC, "isStereo": IS_STEREOSCOPIC}))
        data_channel.send(json.dumps({"type": MessageTypes.IS_DEBUG_DEPTH, "isDebug": IS_DEBUG_DEPTH}))
        if IS_DEBUG_DEPTH:
            log(f"Sent debug depth value: {DEBUG_DEPTH}m", Log.BLUE)

    @data_channel.on("close")
    def on_data_close():
        grabber.close()
        log("DataChannel closed.", Log.RED)

    @control_channel.on("open")
    async def on_control_open():
        log("Camera control channel opened.", Log.GREEN)
        asyncio.create_task(send_pose_data(control_channel, queues))
