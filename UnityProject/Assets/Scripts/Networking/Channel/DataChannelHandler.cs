using System.Collections.Generic;
using UnityEngine;
using Generated.ProtocolConstants;
using ArUcoQuest.UI;

namespace ArUcoQuest.Networking.Channel
{
    /// <summary>
    /// "DATA" チャンネルのメッセージを処理し、FOV / 深度 / 立体視 / デバッグ設定を適用します。
    /// </summary>
    public class DataChannelHandler : MonoBehaviour, IChannelMessageHandler
    {
        public string MessageType => DataChannelTypes.Data;

        public Camera TargetCamera;
        public GameObject BackgroundQuad;
        public float QuadZ = 2.0f;
        public float OverlayTextZ = 0.5f;
        public TextOverlayUI TextOverlayUI;
        public VideoStreamHandler VideoStreamHandler;

        private float maxDepth;
        private bool isStereo;
        private Texture lastDepthTextureLeft;
        private Texture lastDepthTextureRight;
        private Texture2D depthReadbackTex;

        private float nextDepthDebugTime;
        private bool depthDebugEnabled;
        private const float DepthDebugIntervalSec = 1.0f;

        private Renderer quadRenderer;
        private Transform quadTransform;
        private readonly object lockObj = new object();

        private void Start()
        {
            if (BackgroundQuad != null)
            {
                quadRenderer = BackgroundQuad.GetComponent<Renderer>();
                quadTransform = BackgroundQuad.GetComponent<Transform>();
            }
        }

        public void ProcessMessage(string json)
        {
            if (string.IsNullOrWhiteSpace(json))
            {
                Debug.LogWarning("[DataChannelHandler] Empty JSON message");
                return;
            }

            MessageHeader header = JsonUtility.FromJson<MessageHeader>(json);
            Debug.Log("[DataChannelHandler] JSON type = '" + header.type + "'");

            switch (header.type)
            {
                case MessageTypes.FovUpdate:
                    HandleFovUpdate(json);
                    break;
                case MessageTypes.MaxDepthMeters:
                    HandleMaxDepth(json);
                    break;
                case MessageTypes.IsStereoscopic:
                    HandleStereoscopic(json);
                    break;
                case MessageTypes.IsDebugDepth:
                    HandleDebugDepth(json);
                    break;
                default:
                    Debug.Log("[DataChannelHandler] Unknown type: " + header.type);
                    break;
            }
        }

        private void HandleFovUpdate(string json)
        {
            FovData fovData = JsonUtility.FromJson<FovData>(json);
            float vFov = fovData.vFov;
            lock (lockObj)
            {
                TargetCamera.fieldOfView = vFov;
                float hFov = 2f * Mathf.Atan(Mathf.Tan(vFov * Mathf.Deg2Rad / 2f) * TargetCamera.aspect) * Mathf.Rad2Deg;

                float height = 2f * QuadZ * Mathf.Tan(vFov * Mathf.Deg2Rad / 2f);
                float width = 2f * QuadZ * Mathf.Tan(hFov * Mathf.Deg2Rad / 2f);
                quadTransform.localPosition = new Vector3(0f, 0f, QuadZ);
                quadTransform.localScale = new Vector3(width, height, 1f);

                TextOverlayUI?.UpdateLayout(vFov, TargetCamera.aspect, OverlayTextZ);
            }
            Debug.Log("[DataChannelHandler] FOV updated: vFov=" + vFov);
        }

        private void HandleMaxDepth(string json)
        {
            MaxDepthData maxDepthData = JsonUtility.FromJson<MaxDepthData>(json);
            maxDepth = maxDepthData.maxDepth;
            Debug.Log("[DataChannelHandler] Max depth: " + maxDepth);
        }

        private void HandleStereoscopic(string json)
        {
            StereoscopicData stereoData = JsonUtility.FromJson<StereoscopicData>(json);
            isStereo = stereoData.isStereo;
            Debug.Log("[DataChannelHandler] Is Stereoscopic: " + isStereo);
        }

        private void HandleDebugDepth(string json)
        {
            DebugDepthData debugData = JsonUtility.FromJson<DebugDepthData>(json);
            depthDebugEnabled = debugData.isDebug;
            Debug.Log("[DataChannelHandler] Depth debug enabled: " + depthDebugEnabled);
        }

        private void Update()
        {
            if (VideoStreamHandler != null)
            {
                lastDepthTextureLeft = VideoStreamHandler.LastDepthTextureLeft;
                lastDepthTextureRight = VideoStreamHandler.LastDepthTextureRight;
            }

            UpdateShaderTextures();
            UpdateDebugDepth();
        }

        public void UpdateShaderTextures()
        {
            if (quadRenderer == null) return;

            var mat = quadRenderer.material;
            if (lastDepthTextureLeft != null) mat.SetTexture("_DepthTexLeft", lastDepthTextureLeft);
            if (lastDepthTextureRight != null) mat.SetTexture("_DepthTexRight", lastDepthTextureRight);
            if (maxDepth != 0f) mat.SetFloat("_MaxDepthMeters", maxDepth);
            if (isStereo) mat.EnableKeyword("STEREOSCOPIC_ON");
            else mat.DisableKeyword("STEREOSCOPIC_ON");
        }

        public void UpdateDebugDepth()
        {
            if (depthDebugEnabled && lastDepthTextureLeft != null && lastDepthTextureRight != null && maxDepth > 0f && Time.time >= nextDepthDebugTime)
            {
                nextDepthDebugTime = Time.time + Mathf.Max(0.1f, DepthDebugIntervalSec);
                DebugDepthOnePixel(lastDepthTextureLeft, maxDepth);
                DebugDepthOnePixel(lastDepthTextureRight, maxDepth);
            }
        }

        private void DebugDepthOnePixel(Texture src, float maxDepthMeters)
        {
            int w = src.width;
            int h = src.height;
            if (w <= 0 || h <= 0) return;

            if (depthReadbackTex == null || depthReadbackTex.width != w || depthReadbackTex.height != h)
            {
                depthReadbackTex = new Texture2D(w, h, TextureFormat.RGBA32, false, true);
            }

            var rt = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            Graphics.Blit(src, rt);

            var prev = RenderTexture.active;
            RenderTexture.active = rt;
            depthReadbackTex.ReadPixels(new Rect(0, 0, w, h), 0, 0, false);
            depthReadbackTex.Apply(false, false);
            RenderTexture.active = prev;
            RenderTexture.ReleaseTemporary(rt);

            foreach (var p in new Vector2Int[] { new(w / 2, h / 2) })
            {
                int x = p.x;
                int y = p.y;
                Color c = depthReadbackTex.GetPixel(x, y);

                float rLin = c.r;
                float gLin = c.g;
                float bLin = c.b;

                float rGamma = Mathf.LinearToGammaSpace(rLin);
                float gGamma = Mathf.LinearToGammaSpace(gLin);
                float bGamma = Mathf.LinearToGammaSpace(bLin);

                int r8Lin = Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(rLin) * 255f), 0, 255);
                int g8Lin = Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(gLin) * 255f), 0, 255);
                int b8Lin = Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(bLin) * 255f), 0, 255);
                int r8Gamma = Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(rGamma) * 255f), 0, 255);
                int g8Gamma = Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(gGamma) * 255f), 0, 255);
                int b8Gamma = Mathf.Clamp(Mathf.RoundToInt(Mathf.Clamp01(bGamma) * 255f), 0, 255);

                int depth16Lin = r8Lin * 256 + g8Lin;
                int depth16Gamma = r8Gamma * 256 + g8Gamma;
                float depthMetersLin = (depth16Lin / 65535.0f) * maxDepthMeters;
                float depthMetersGamma = (depth16Gamma / 65535.0f) * maxDepthMeters;

                Debug.Log(
                    nextDepthDebugTime + " " +
                    $"x={x}, y={y} " +
                    $"lin8=({r8Lin},{g8Lin},{b8Lin}) depthLin~{depthMetersLin:F3}m " +
                    $"gamma8=({r8Gamma},{g8Gamma},{b8Gamma}) depthGamma~{depthMetersGamma:F3}m "
                );
            }
        }

        [System.Serializable]
        public class MessageHeader
        {
            public string type;
        }

        [System.Serializable]
        public class FovData
        {
            public string type;
            public float vFov;
        }

        [System.Serializable]
        public class MaxDepthData
        {
            public string type;
            public float maxDepth;
        }

        [System.Serializable]
        public class StereoscopicData
        {
            public string type;
            public bool isStereo;
        }

        [System.Serializable]
        public class DebugDepthData
        {
            public string type;
            public bool isDebug;
        }
    }
}
