using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Unity.WebRTC;
using WebSocketSharp;

namespace ArUcoQuest.Networking
{
    /// <summary>
    /// RTCPeerConnectionのライフサイクル、WebSocketシグナリング、ICE/SDP処理を担当します。
    /// </summary>
    public class WebRTCManager : MonoBehaviour
    {
        public string SignalingIP;

        public event Action<RTCDataChannel> OnDataChannelReceived;
        public event Action<string, VideoStreamTrack> OnVideoTrackReceived;

        private RTCPeerConnection pc;
        private RTCConfiguration config;
        private WebSocket ws;

        private Queue<string> sdpQueue = new Queue<string>();
        private Queue<string> candidateQueue = new Queue<string>();
        private List<RTCIceCandidateInit> pendingCandidates = new List<RTCIceCandidateInit>();
        private bool remoteDescSet = false;

        private void Start()
        {
            StartCoroutine(WebRTC.Update());

            // STUN サーバ設定
            config = new RTCConfiguration
            {
                iceServers = new RTCIceServer[]
                {
                    new RTCIceServer
                    {
                        urls = new[] { "stun:stun.l.google.com:19302" }
                    }
                }
            };

            // シグナリング用 WebSocket に接続
            ws = new WebSocket($"ws://{SignalingIP}:8080");
            ws.OnOpen += (s, e) => { Debug.Log("[Unity] WS opened"); };
            ws.OnError += (s, e) => { Debug.LogWarning("[Unity] WS error: " + e.Message); };
            ws.OnClose += (s, e) => { Debug.Log("[Unity] WS closed: " + e.Reason); };
            
            ws.OnMessage += (s, e) =>
            {
                string text = e.Data;
                if (text.Contains("\"type\":\"candidate\"") || text.Contains("\"type\": \"candidate\""))
                {
                    lock (candidateQueue) candidateQueue.Enqueue(text);
                }
                else
                {
                    lock (sdpQueue) sdpQueue.Enqueue(text);
                }
            };
            ws.ConnectAsync();

            StartCoroutine(SetupConnection());
            StartCoroutine(ProcessCandidateQueue());
        }

        IEnumerator SetupConnection()
        {
            pc = new RTCPeerConnection(ref config);

            pc.OnTrack = e =>
            {
                var mid = e.Transceiver.Mid;
                if (e.Track is VideoStreamTrack videoTrack)
                {
                    OnVideoTrackReceived?.Invoke(mid, videoTrack);
                }
            };

            // Offerの受信（タイムアウトあり）
            string offerMsg = null;
            float timeout = 30f;    // sec
            float start = Time.time;
            while (Time.time - start < timeout)
            {
                lock (sdpQueue)
                {
                    if (sdpQueue.Count > 0)
                    {
                        offerMsg = sdpQueue.Dequeue();
                        break;
                    }
                }
                yield return null;
            }
            if (string.IsNullOrEmpty(offerMsg))
            {
                Debug.LogWarning("[Unity] No offer received within timeout.");
                yield break;
            }

            var sdpMsg = JsonUtility.FromJson<SDPMessage>(offerMsg);
            if (sdpMsg == null || sdpMsg.type != "offer")
            {
                Debug.LogWarning("[Unity] Received message is not a valid offer.");
                yield break;
            }

            var offerDesc = new RTCSessionDescription { type = RTCSdpType.Offer, sdp = sdpMsg.sdp };
            var opRemote = pc.SetRemoteDescription(ref offerDesc);
            yield return opRemote;
            if (opRemote.IsError)
            {
                Debug.LogError("[Unity] SetRemoteDescription failed: " + opRemote.Error.message);
                yield break;
            }

            var opAnswer = pc.CreateAnswer();
            yield return opAnswer;
            if (opAnswer.IsError)
            {
                Debug.LogError("[Unity] CreateAnswer failed: " + opAnswer.Error.message);
                yield break;
            }
            var answerDesc = opAnswer.Desc;
            var opLocal = pc.SetLocalDescription(ref answerDesc);
            yield return opLocal;
            if (opLocal.IsError)
            {
                Debug.LogError("[Unity] SetLocalDescription failed: " + opLocal.Error.message);
                yield break;
            }

            if (ws != null && ws.IsAlive)
            {
                var reply = new SDPMessage { type = "answer", sdp = answerDesc.sdp };
                ws.Send(JsonUtility.ToJson(reply));
                Debug.Log("[Unity] Sent Answer.");
            }

            remoteDescSet = true;
            if (pendingCandidates.Count > 0)
            {
                foreach (var c in pendingCandidates)
                {
                    var cand = new RTCIceCandidate(c);
                    pc.AddIceCandidate(cand);
                }
                pendingCandidates.Clear();
                Debug.Log("[Unity] Flushed pending candidates");
            }

            pc.OnIceCandidate = candidate =>
            {
                if (candidate == null) return;
                var cm = new CandidateMessage
                {
                    type = "candidate",
                    candidate = candidate.Candidate,
                    sdpMid = candidate.SdpMid,
                    sdpMLineIndex = candidate.SdpMLineIndex
                };
                if (ws != null && ws.IsAlive) ws.Send(JsonUtility.ToJson(cm));
            };
            pc.OnIceConnectionChange = state => { Debug.Log("[Unity] ICE state: " + state.ToString()); };

            pc.OnDataChannel = channel =>
            {
                OnDataChannelReceived?.Invoke(channel);
            };
        }

        IEnumerator ProcessCandidateQueue()
        {
            while (true)
            {
                string msg = null;
                lock (candidateQueue)
                {
                    if (candidateQueue.Count > 0) msg = candidateQueue.Dequeue();
                }

                if (!string.IsNullOrEmpty(msg))
                {
                    var cm = JsonUtility.FromJson<CandidateMessage>(msg);
                    if (cm != null && cm.type == "candidate")
                    {
                        var init = new RTCIceCandidateInit { candidate = cm.candidate, sdpMid = cm.sdpMid, sdpMLineIndex = cm.sdpMLineIndex };
                        if (remoteDescSet && pc != null)
                        {
                            var candObj = new RTCIceCandidate(init);
                            pc.AddIceCandidate(candObj);
                        }
                        else
                        {
                            pendingCandidates.Add(init);
                        }
                    }
                }

                yield return null;
            }
        }

        private void OnDestroy()
        {
            pc?.Close();
            pc?.Dispose();
            if (ws != null)
            {
                ws.Close();
                ws = null;
            }
        }

        [System.Serializable]
        public class SDPMessage
        {
            public string type;
            public string sdp;
        }

        [System.Serializable]
        public class CandidateMessage
        {
            public string type;
            public string candidate;
            public string sdpMid;
            public int? sdpMLineIndex;
        }
    }
}
