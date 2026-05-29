using UnityEngine;
using Unity.WebRTC;

namespace ArUcoQuest.Networking
{
    /// <summary>
    /// WebRTC映像トラックの受信とRGBシェーダの更新、深度テクスチャの保持を担当します。
    /// </summary>
    public class VideoStreamHandler : MonoBehaviour
    {
        public GameObject BackgroundQuad;
        public WebRTCManager WebRTCManager;

        private Renderer quadRenderer;
        private Texture lastRGBTextureLeft;
        private Texture lastRGBTextureRight;
        private Texture lastDepthTextureLeft;
        private Texture lastDepthTextureRight;

        public Texture LastDepthTextureLeft => lastDepthTextureLeft;
        public Texture LastDepthTextureRight => lastDepthTextureRight;

        private void Start()
        {
            if (BackgroundQuad != null)
            {
                quadRenderer = BackgroundQuad.GetComponent<Renderer>();
            }

            if (WebRTCManager != null)
            {
                WebRTCManager.OnVideoTrackReceived += HandleVideoTrackReceived;
            }
            else
            {
                Debug.LogWarning("[Unity] VideoStreamHandler: WebRTCManager is not assigned.");
            }
        }

        private void HandleVideoTrackReceived(string mid, VideoStreamTrack videoTrack)
        {
            if (mid == "0")
            {
                videoTrack.OnVideoReceived += texture =>
                {
                    lastRGBTextureLeft = texture;
                    lastRGBTextureLeft.filterMode = FilterMode.Point;
                };
            }
            else if (mid == "1")
            {
                videoTrack.OnVideoReceived += texture =>
                {
                    lastDepthTextureLeft = texture;
                    lastDepthTextureLeft.filterMode = FilterMode.Point;
                };
            }
            else if (mid == "2")
            {
                videoTrack.OnVideoReceived += texture =>
                {
                    lastRGBTextureRight = texture;
                    lastRGBTextureRight.filterMode = FilterMode.Point;
                };
            }
            else if (mid == "3")
            {
                videoTrack.OnVideoReceived += texture =>
                {
                    lastDepthTextureRight = texture;
                    lastDepthTextureRight.filterMode = FilterMode.Point;
                };
            }
        }

        private void Update()
        {
            if (quadRenderer != null)
            {
                var mat = quadRenderer.material;
                if (lastRGBTextureLeft != null) mat.SetTexture("_RGBTexLeft", lastRGBTextureLeft);
                if (lastRGBTextureRight != null) mat.SetTexture("_RGBTexRight", lastRGBTextureRight);
            }
        }
    }
}
