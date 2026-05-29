using UnityEngine;
using ArUcoQuest.Networking.Channel;
using Generated.ProtocolConstants;

namespace ArUcoQuest.SceneCamera
{
    /// <summary>
    /// カメラ制御メッセージを解釈し、指定されたカメラのローカル座標・回転を適用します。
    /// </summary>
    public class CameraControlHandler : MonoBehaviour, IChannelMessageHandler
    {
        public string MessageType => DataChannelTypes.CameraControl;

        public Camera TargetCamera;

        private readonly object lockObj = new object();

        public void ProcessMessage(string json)
        {
            if (string.IsNullOrWhiteSpace(json))
            {
                Debug.LogWarning("[CameraControlHandler] Empty camera control JSON message");
                return;
            }

            CameraPose cameraPose = JsonUtility.FromJson<CameraPose>(json);
            if (cameraPose == null)
            {
                Debug.LogWarning("[CameraControlHandler] Failed to parse camera pose JSON.");
                return;
            }

            ApplyCameraPose(cameraPose);
        }

        private void ApplyCameraPose(CameraPose pose)
        {
            lock (lockObj)
            {
                if (TargetCamera != null)
                {
                    TargetCamera.transform.localPosition = new Vector3(pose.px, pose.py, pose.pz);
                    TargetCamera.transform.localRotation = new Quaternion(pose.qx, pose.qy, pose.qz, pose.qw);
                }
            }
        }

        [System.Serializable]
        public class CameraPose
        {
            public float px;
            public float py;
            public float pz;
            public float qx;
            public float qy;
            public float qz;
            public float qw;
        }
    }
}
