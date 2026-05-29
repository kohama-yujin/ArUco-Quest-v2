# config.py
from enum import Enum


class CoordinateUnit(Enum):
    METERS = "meters"
    CENTIMETERS = "centimeters"
    MILLIMETERS = "millimeters"


COORDINATES_UNIT = CoordinateUnit.METERS
MARKER_SIZE = 0.06
MARKER_CONFIG = {
    0: [-0.1085, 0.065, 0.0],
    1: [0.1085, 0.065, 0.0],
    2: [0.1085, -0.065, 0.0],
    3: [-0.1085, -0.065, 0.0],
}

MAX_DEPTH = 1.0

# ステレオスコピック表示設定
IS_STEREOSCOPIC = True

# ビューアの表示設定
IS_RGB_VIEWER = False
IS_DEPTH_VIEWER = False

# デバッグ用の深度表示設定
IS_DEBUG_DEPTH = False
DEBUG_DEPTH = 0.3
