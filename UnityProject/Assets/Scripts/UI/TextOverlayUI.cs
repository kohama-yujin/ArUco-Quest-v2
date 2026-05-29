using TMPro;
using UnityEngine;

namespace ArUcoQuest.UI
{
    /// <summary>
    /// テキストオーバーレイの表示・自動消去・キャンバスレイアウト管理を担当します。
    /// DataChannelHandler の FOV 更新時にキャンバスサイズを再計算するための
    /// UpdateCanvasLayout() を公開しています。
    /// </summary>
    public class TextOverlayUI : MonoBehaviour
    {
        [Header("References")]
        public TextMeshProUGUI OverlayText;

        [Header("Settings")]
        public float DefaultDuration = 2f;

        private string currentText = "";
        private float expireTime;

        /// <summary>オーバーレイが所属する Canvas への参照。</summary>
        public Canvas OverlayCanvas =>
            OverlayText != null ? OverlayText.GetComponentInParent<Canvas>() : null;

        /// <summary>指定したテキストを表示します。duration が省略された場合は DefaultDuration を使います。</summary>
        public void Show(string text, float duration = -1f)
        {
            if (string.IsNullOrEmpty(text)) return;

            currentText = text;
            expireTime = Time.time + (duration < 0f ? DefaultDuration : duration);

            if (OverlayText == null)
            {
                Debug.LogWarning("[TextOverlayUI] OverlayText is not assigned.");
                return;
            }

            try
            {
                if (!OverlayText.gameObject.activeInHierarchy)
                {
                    OverlayText.gameObject.SetActive(true);
                }

                OverlayText.enabled = true;
                OverlayText.text = text;
            }
            catch (System.Exception e)
            {
                Debug.LogError("[TextOverlayUI] Failed to show text: " + e.Message);
            }
        }

        /// <summary>
        /// FOV 更新時に呼び出されます。キャンバスと TextMeshProUGUI の RectTransform を再調整します。
        /// </summary>
        public void UpdateLayout(float vFov, float aspect, float overlayTextZ)
        {
            float hFov = 2f * Mathf.Atan(Mathf.Tan(vFov * Mathf.Deg2Rad / 2f) * aspect) * Mathf.Rad2Deg;
            float height = 2f * overlayTextZ * Mathf.Tan(vFov * Mathf.Deg2Rad / 2f);
            float width = 2f * overlayTextZ * Mathf.Tan(hFov * Mathf.Deg2Rad / 2f);

            UpdateCanvasLayout(width, height, overlayTextZ);
        }

        /// <summary>
        /// FOV 更新時に呼び出されます。キャンバスと TextMeshProUGUI の RectTransform を再調整します。
        /// </summary>
        public void UpdateCanvasLayout(float width, float height, float overlayTextZ)
        {
            if (OverlayText == null) return;

            Canvas canvas = OverlayCanvas;
            if (canvas == null) return;

            RectTransform canvasRect = canvas.GetComponent<RectTransform>();
            canvasRect.sizeDelta = new Vector2(width, height);
            canvasRect.localPosition = new Vector3(0f, 0f, overlayTextZ);
            canvasRect.localRotation = Quaternion.identity;

            RectTransform rect = OverlayText.rectTransform;
            rect.sizeDelta = new Vector2(width * 1000, 50);
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = new Vector2(0f, -height);
        }

        private void Update()
        {
            if (!string.IsNullOrEmpty(currentText) && Time.time >= expireTime)
            {
                currentText = string.Empty;
                if (OverlayText == null) return;

                try
                {
                    OverlayText.text = string.Empty;
                }
                catch (System.Exception e)
                {
                    Debug.LogError("[TextOverlayUI] Failed to clear text: " + e.Message);
                }
            }
        }
    }
}
