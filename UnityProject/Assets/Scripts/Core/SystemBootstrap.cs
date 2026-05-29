using UnityEngine;
using TMPro;
using ArUcoQuest.Networking;
using ArUcoQuest.Networking.Channel;
using ArUcoQuest.SceneCamera;
using ArUcoQuest.UI;

namespace ArUcoQuest.Core
{
    /// <summary>
    /// Networking / UI / ????????????????????????????
    /// </summary>
    public class SystemBootstrap : MonoBehaviour
    {
        [Header("Signaling Settings")]
        public string SignalingIP = "127.0.0.1";

        [Header("Components Mapping")]
        public Camera TargetCamera;
        public GameObject BackgroundQuad;
        public float QuadZ = 2.0f;
        public float OverlayTextZ = 0.5f;

        [Header("Text Overlay Settings")]
        public TextMeshProUGUI OverlayText;
        public float TextDefaultDuration = 2f;

        private WebRTCManager webRTCManager;
        private VideoStreamHandler videoStreamHandler;
        private ChannelRouter channelRouter;
        private DataChannelHandler dataChannelHandler;
        private CameraControlHandler cameraControlHandler;
        private TextOverlayUI textOverlayUI;

        private void Awake()
        {
            EnsureComponents();
        }

        private void Start()
        {
            ConfigureDependencies();
        }

        private void EnsureComponents()
        {
            if (webRTCManager == null) webRTCManager = gameObject.GetComponent<WebRTCManager>() ?? gameObject.AddComponent<WebRTCManager>();
            if (videoStreamHandler == null) videoStreamHandler = gameObject.GetComponent<VideoStreamHandler>() ?? gameObject.AddComponent<VideoStreamHandler>();
            if (channelRouter == null) channelRouter = gameObject.GetComponent<ChannelRouter>() ?? gameObject.AddComponent<ChannelRouter>();
            if (dataChannelHandler == null) dataChannelHandler = gameObject.GetComponent<DataChannelHandler>() ?? gameObject.AddComponent<DataChannelHandler>();
            if (cameraControlHandler == null) cameraControlHandler = gameObject.GetComponent<CameraControlHandler>() ?? gameObject.AddComponent<CameraControlHandler>();
            if (textOverlayUI == null) textOverlayUI = gameObject.GetComponent<TextOverlayUI>() ?? gameObject.AddComponent<TextOverlayUI>();
        }

        private void ConfigureDependencies()
        {
            webRTCManager.SignalingIP = SignalingIP;

            videoStreamHandler.BackgroundQuad = BackgroundQuad;
            videoStreamHandler.WebRTCManager = webRTCManager;

            channelRouter.WebRTCManager = webRTCManager;

            dataChannelHandler.TargetCamera = TargetCamera;
            dataChannelHandler.BackgroundQuad = BackgroundQuad;
            dataChannelHandler.QuadZ = QuadZ;
            dataChannelHandler.OverlayTextZ = OverlayTextZ;
            dataChannelHandler.TextOverlayUI = textOverlayUI;
            dataChannelHandler.VideoStreamHandler = videoStreamHandler;

            cameraControlHandler.TargetCamera = TargetCamera;

            textOverlayUI.OverlayText = OverlayText;
            textOverlayUI.DefaultDuration = TextDefaultDuration;

            channelRouter.RegisterHandler(dataChannelHandler);
            channelRouter.RegisterHandler(cameraControlHandler);
        }
    }
}
