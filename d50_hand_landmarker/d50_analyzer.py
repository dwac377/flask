"""사진 속 손 모양을 판독하고 기존 CSV 기록을 읽는다."""

import csv
from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision
from PIL import Image, ImageOps

# with_name()은 현재 파일과 같은 폴더 안에서 파일명만 바꾼 경로를 만든다.
CSV_PATH = Path(__file__).with_name("events.csv")
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
MAX_PIXELS = 12_000_000
FINGER_PAIRS = [(8, 6), (12, 10), (16, 14), (20, 18)]
SHAPES = {0: "바위", 2: "가위", 4: "보"}


class InvalidPhoto(ValueError):
    """열거나 읽을 수 없는 사진에 대한 입력 오류."""


def load_photo(image_path):
    """사진 경로에서 JPEG·PNG를 읽어 MediaPipe용 RGB 이미지를 반환한다."""
    try:
        # open()은 지정한 경로를 읽어 Pillow 이미지 객체로 열어 준다.
        with Image.open(image_path, formats=("JPEG", "PNG")) as photo:
            if photo.width * photo.height > MAX_PIXELS:
                raise InvalidPhoto("사진의 픽셀 수가 1,200만 이하여야 합니다.")
            # exif_transpose()로 촬영 방향을 반영하고 convert()로 RGB로 바꾼다.
            rgb = ImageOps.exif_transpose(photo).convert("RGB")
    except Image.DecompressionBombError as error:
        raise InvalidPhoto("사진의 픽셀 수가 1,200만 이하여야 합니다.") from error
    except OSError as error:
        raise InvalidPhoto("사진을 읽을 수 없습니다. JPG 또는 PNG 사진을 골라 주세요.") from error
    # asarray()로 픽셀 배열을 만들고 mp.Image()에 모델 입력으로 넘긴다.
    return mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(rgb))
ㅋ

def count_fingers(hand):
    """손 관절점을 받아 끝이 마디보다 위에 있는 검지부터 새끼까지의 개수를 반환한다."""
    count = 0
    for tip, joint in FINGER_PAIRS:
        if hand[tip].y < hand[joint].y:
            count += 1
    return count


def analyze(image_path):
    """펴진 손가락 수로 가위·바위·보를 판정하고 결과와 설명을 반환한다."""
    image = load_photo(image_path)
    # 모델 파일을 지정하고 사진 한 장에서 손 한 개를 찾도록 설정한다.
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
    )
    # create_from_options()로 검출기를 만들고 블록 끝에서 정리한다.
    with vision.HandLandmarker.create_from_options(options) as detector:
        result = detector.detect(image)  # 사진에서 손 관절점을 찾는다.

    if not result.hand_landmarks:
        return {"result": "판독 불가", "detail": "사진에서 손을 찾지 못했습니다."}

    count = count_fingers(result.hand_landmarks[0])
    shape = SHAPES.get(count, "모름")  # 개수에 맞는 이름이 없으면 모름을 쓴다.
    return {"result": shape, "detail": f"펴진 손가락 {count}개 (엄지 제외)"}


def read_records():
    """CSV의 시각·카메라·판정값을 딕셔너리 목록으로 반환한다."""
    rows = []
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as csv_file:
        # reader()는 CSV 한 행을 읽을 때마다 열 값의 목록을 돌려준다.
        for fields in csv.reader(csv_file):
            row = {
                "time": fields[0],
                "camera": fields[1],
                "value": fields[2],
            }
            rows.append(row)  # 읽은 기록을 목록 끝에 추가한다.
    return rows
