using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using Unity.WebRTC;
using Generated.ProtocolConstants;

namespace ArUcoQuest.Networking.Channel
{
    /// <summary>
    /// WebRTC DataChannel の受信、ラベル毎のキュー管理、および毎フレームのデシリアライズ/ディスパッチを行います。
    /// </summary>
    public class ChannelRouter : MonoBehaviour
    {
        public WebRTCManager WebRTCManager;

        private RTCDataChannel dataChannel;
        private RTCDataChannel cameraControlChannel;

        private Queue<byte[]> dataQueue = new Queue<byte[]>();
        private Queue<byte[]> cameraControlQueue = new Queue<byte[]>();

        private readonly Dictionary<string, IChannelMessageHandler> handlers = new Dictionary<string, IChannelMessageHandler>();

        /// <summary>Register a handler implementing IChannelMessageHandler.</summary>
        public void RegisterHandler(IChannelMessageHandler handler)
        {
            if (handler == null) return;
            handlers[handler.MessageType] = handler;
        }

        private void Start()
        {
            if (WebRTCManager != null)
            {
                WebRTCManager.OnDataChannelReceived += HandleDataChannelReceived;
            }
            else
            {
                Debug.LogWarning("[Unity] ChannelRouter: WebRTCManager is not assigned.");
            }
        }

        private void HandleDataChannelReceived(RTCDataChannel channel)
        {
            Debug.Log("[Unity] Incoming DataChannel: " + channel.Label);
            switch (channel.Label)
            {
                case DataChannelTypes.Data:
                    dataChannel = channel;
                    if (channel.ReadyState == RTCDataChannelState.Open) SetupDataChannelCallbacks(channel);
                    else channel.OnOpen += () => SetupDataChannelCallbacks(channel);
                    channel.OnClose += () => { Debug.LogWarning("[Unity] data channel Closed."); dataChannel = null; };
                    channel.OnError += e => Debug.LogError("[Unity] data channel Error: " + e);
                    break;
                case DataChannelTypes.CameraControl:
                    cameraControlChannel = channel;
                    if (channel.ReadyState == RTCDataChannelState.Open) SetupCameraControlChannelCallbacks(channel);
                    else channel.OnOpen += () => SetupCameraControlChannelCallbacks(channel);
                    channel.OnClose += () => { Debug.LogWarning("[Unity] camera control channel Closed."); cameraControlChannel = null; };
                    channel.OnError += e => Debug.LogError("[Unity] camera control channel Error: " + e);
                    break;
                default:
                    Debug.LogWarning("[Unity] Unknown DataChannel label: " + channel.Label + ", treating as data.");
                    SetupDataChannelCallbacks(channel);
                    break;
            }
        }

        private void SetupDataChannelCallbacks(RTCDataChannel channel) => channel.OnMessage += bytes => dataQueue.Enqueue(bytes);
        private void SetupCameraControlChannelCallbacks(RTCDataChannel channel) => channel.OnMessage += bytes => cameraControlQueue.Enqueue(bytes);

        private void Update()
        {
            ProcessQueue(dataQueue, DataChannelTypes.Data);
            ProcessQueue(cameraControlQueue, DataChannelTypes.CameraControl);
        }

        private void ProcessQueue(Queue<byte[]> queue, string type)
        {
            if (queue.TryDequeue(out var bytes))
            {
                var json = Encoding.UTF8.GetString(bytes);
                if (handlers.TryGetValue(type, out var handler)) handler.ProcessMessage(json);
            }
        }

        private void OnDestroy()
        {
            dataChannel?.Dispose();
            cameraControlChannel?.Dispose();
        }
    }
}
