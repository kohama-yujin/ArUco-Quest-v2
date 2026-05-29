import asyncio
import json
from utils.logger import Log, log

async def send_pose_data(channel, queues):
    while True:
        pose_dict = None

        try:
            # キュー変更まで待機
            pose_dict = await queues.pose_queue.get()

            # チャンネル状態チェック
            if channel.readyState != 'open':
                log(f"Error: DataChannel state changed to '{channel.readyState}'. Aborting send.", Log.RED)
                break

            pose_json = json.dumps({
                "px": pose_dict["trans"][0],
                "py": pose_dict["trans"][1],
                "pz": pose_dict["trans"][2],
                "qx": pose_dict["quat"][0],
                "qy": pose_dict["quat"][1],
                "qz": pose_dict["quat"][2],
                "qw": pose_dict["quat"][3],
            })
            
            # DataChannelで送信
            channel.send(pose_json)
            await asyncio.sleep(0.01)

        except Exception as e:
            # 送信エラー
            log(f"Error sending pose data: {type(e).__name__} - {e}", Log.RED)
            break

        finally:
            if pose_dict is not None:
                # キューから取り出したことを通知
                queues.pose_queue.task_done()
