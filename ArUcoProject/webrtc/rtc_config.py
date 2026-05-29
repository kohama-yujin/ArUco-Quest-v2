from aiortc import RTCConfiguration, RTCIceServer


RTC_CONFIG = RTCConfiguration(iceServers=[RTCIceServer(urls=["stun:stun.l.google.com:19302"])])
