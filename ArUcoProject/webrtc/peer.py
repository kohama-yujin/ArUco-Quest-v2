from aiortc import RTCPeerConnection

from config import IS_STEREOSCOPIC
from tracks.depth_track import DepthTrack
from tracks.rgb_track import RGBTrack


def create_peer_with_tracks(rtc_config, grabber, queues):
    pc = RTCPeerConnection(configuration=rtc_config)

    rgb_left_tranceiver = pc.addTransceiver("video", direction="sendonly")
    depth_left_tranceiver = pc.addTransceiver("video", direction="sendonly")
    rgb_left_tranceiver.sender.replaceTrack(RGBTrack(grabber, queues, is_left_eye=True))
    depth_left_tranceiver.sender.replaceTrack(DepthTrack(grabber, is_left_eye=True))

    if IS_STEREOSCOPIC:
        rgb_right_tranceiver = pc.addTransceiver("video", direction="sendonly")
        depth_right_tranceiver = pc.addTransceiver("video", direction="sendonly")
        rgb_right_tranceiver.sender.replaceTrack(RGBTrack(grabber, queues, is_left_eye=False))
        depth_right_tranceiver.sender.replaceTrack(DepthTrack(grabber, is_left_eye=False))

    return pc
