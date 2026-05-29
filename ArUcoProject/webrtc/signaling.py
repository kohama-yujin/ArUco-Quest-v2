import json
import asyncio
from aiortc import RTCSessionDescription

from utils.logger import Log, log


async def send_offer(ws, pc):
    offer = await pc.createOffer()
    await pc.setLocalDescription(offer)
    await ws.send(json.dumps({"type": pc.localDescription.type, "sdp": pc.localDescription.sdp}))
    log("Sent Offer.", Log.GREEN)


def register_local_candidate_forwarding(pc, ws, loop):
    @pc.on("icecandidate")
    def on_icecandidate(candidate):
        if candidate is None:
            return
        message = {
            "type": "candidate",
            "candidate": getattr(candidate, "candidate", None) or str(candidate),
            "sdpMid": getattr(candidate, "sdpMid", None),
            "sdpMLineIndex": getattr(candidate, "sdpMLineIndex", None),
        }
        asyncio.run_coroutine_threadsafe(ws.send(json.dumps(message)), loop)


async def wait_for_answer(ws, pc):
    while True:
        raw_message = await ws.recv()
        try:
            msg = json.loads(raw_message)
        except Exception:
            log("Received non-json message from WS", Log.RED)
            continue

        message_type = msg.get("type")
        if message_type == "answer":
            answer = RTCSessionDescription(msg["sdp"], msg["type"])
            await pc.setRemoteDescription(answer)
            log("Set remote description with answer.", Log.GREEN)
            break
        if message_type == "candidate":
            candidate = {
                "candidate": msg.get("candidate"),
                "sdpMid": msg.get("sdpMid"),
                "sdpMLineIndex": msg.get("sdpMLineIndex"),
            }
            await pc.addIceCandidate(candidate)
            log("Added remote candidate from Unity", Log.GREEN)
            continue
        log(f"Unknown signaling message type: {message_type}", Log.RED)
