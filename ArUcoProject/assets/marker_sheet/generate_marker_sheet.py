import cv2
import numpy as np
from cv2 import aruco

A4_WIDTH_MM = 297
A4_HEIGHT_MM = 210
DPI = 300
MM_TO_INCH = 25.4
WIDTH_PX = int(A4_WIDTH_MM / MM_TO_INCH * DPI)
HEIGHT_PX = int(A4_HEIGHT_MM / MM_TO_INCH * DPI)
MARKER_SIZE_MM = 60
MARKER_SIZE_PX = int(MARKER_SIZE_MM / MM_TO_INCH * DPI)
MARKER_SIZE_M = MARKER_SIZE_MM / 1000.0
MARKER_IDS = [0, 1, 2, 3]
MARGIN_X_MM = 10
MARGIN_Y_MM = 10
MARGIN_X_PX = int(MARGIN_X_MM / MM_TO_INCH * DPI)
MARGIN_Y_PX = int(MARGIN_Y_MM / MM_TO_INCH * DPI)


def create_marker_sheet():
    img = np.ones((HEIGHT_PX, WIDTH_PX), dtype=np.uint8) * 255
    aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
    marker_config = {}
    centers_px = [
        (MARGIN_X_PX + MARKER_SIZE_PX // 2, MARGIN_Y_PX + MARKER_SIZE_PX // 2),
        (WIDTH_PX - (MARGIN_X_PX + MARKER_SIZE_PX // 2), MARGIN_Y_PX + MARKER_SIZE_PX // 2),
        (WIDTH_PX - (MARGIN_X_PX + MARKER_SIZE_PX // 2), HEIGHT_PX - (MARGIN_Y_PX + MARKER_SIZE_PX // 2)),
        (MARGIN_X_PX + MARKER_SIZE_PX // 2, HEIGHT_PX - (MARGIN_Y_PX + MARKER_SIZE_PX // 2)),
    ]
    centers_mm = [
        (-A4_WIDTH_MM / 2 + MARGIN_X_MM + MARKER_SIZE_MM / 2, -A4_HEIGHT_MM / 2 + MARGIN_Y_MM + MARKER_SIZE_MM / 2),
        (A4_WIDTH_MM / 2 - (MARGIN_X_MM + MARKER_SIZE_MM / 2), -A4_HEIGHT_MM / 2 + MARGIN_Y_MM + MARKER_SIZE_MM / 2),
        (A4_WIDTH_MM / 2 - (MARGIN_X_MM + MARKER_SIZE_MM / 2), A4_HEIGHT_MM / 2 - (MARGIN_Y_MM + MARKER_SIZE_MM / 2)),
        (-A4_WIDTH_MM / 2 + MARGIN_X_MM + MARKER_SIZE_MM / 2, A4_HEIGHT_MM / 2 - (MARGIN_Y_MM + MARKER_SIZE_MM / 2)),
    ]

    for i, marker_id in enumerate(MARKER_IDS):
        marker_img = aruco.generateImageMarker(aruco_dict, marker_id, MARKER_SIZE_PX)
        c_px = centers_px[i]
        x_start = c_px[0] - MARKER_SIZE_PX // 2
        y_start = c_px[1] - MARKER_SIZE_PX // 2
        img[y_start : y_start + MARKER_SIZE_PX, x_start : x_start + MARKER_SIZE_PX] = marker_img
        c_mm = centers_mm[i]
        marker_config[marker_id] = [c_mm[0] / 1000.0, -(c_mm[1] / 1000.0), 0.0]

    output_filename = "marker_sheet_A4.png"
    cv2.imwrite(output_filename, img)
    print(f"Generated {output_filename}")
    print("\n# Copy and paste the following into config.py:")
    print(f"MARKER_SIZE = {MARKER_SIZE_M}")
    print("MARKER_CONFIG = {")
    for mid, pos in marker_config.items():
        print(f"    {mid}: {pos}, # ID: [x, y, z]")
    print("}")


if __name__ == "__main__":
    create_marker_sheet()
