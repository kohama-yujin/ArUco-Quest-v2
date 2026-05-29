import asyncio

from webrtc.sender import WebRTCSender


async def main():
    sender = WebRTCSender()
    await sender.start()


if __name__ == "__main__":
    asyncio.run(main())
