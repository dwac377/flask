"""사진에서 손 모양을 판독하고 CSV 기록을 읽고 쓰는 함수 모음."""
import csv
import time
from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision
from PIL import Image, ImageOps

CSV_PATH = Path(__file__).with_name("events.csv")
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
MAX_PIXELS = 12_000_000
# 검지부터 새끼손가락까지의 (손가락 끝, 비교할 마디) 관절점 번호.
FINGER_PAIRS = [(8, 6), (12, 10), (16, 14), (20, 18)]
SHAPES = {0: "바위", 2: "가위", 4: "보"}


class InvalidPhoto(ValueError):
    """지원 형식, 읽기, 픽셀 수 검사에 실패했을 때 앱에 전달하는 입력 오류."""


def load_photo(image_path):
    """파일 경로를 받아 MediaPipe가 읽을 수 있는 RGB 이미지로 변환한다.


    Pillow로 실제 사진 형식과 픽셀 수를 검사한다. 읽을 수 없거나 크기
    제한을 넘긴 사진은 InvalidPhoto 예외로 호출한 쪽에 알린다.
    """
    try:
        with Image.open(image_path, formats=("JPEG", "PNG")) as photo:
            if photo.width * photo.height > MAX_PIXELS:
                raise InvalidPhoto("사진의 픽셀 수가 1,200만 이하여야 합니다.")
            # EXIF에 저장된 촬영 방향을 적용하고 색상 채널을 RGB로 맞춘다.
            rgb = ImageOps.exif_transpose(photo).convert("RGB")

    except Image.DecompressionBombError as error:
        raise InvalidPhoto("사진의 픽셀 수가 1,200만 이하여야 합니다.") from error

    except OSError as error:
        raise InvalidPhoto("사진을 읽을 수 없습니다. JPG 또는 PNG 사진을 골라 주세요.") from error

    return mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(rgb))


def count_fingers(hand):
    """손가락 끝이 마디보다 위에 있는 검지~새끼의 개수를 센다."""
    count = 0
    for tip, joint in FINGER_PAIRS:
        # 이미지 좌표는 아래로 갈수록 y가 커지므로 작은 값이 더 위에 있다.
        if hand[tip].y < hand[joint].y:
            count += 1
    return count


def analyze(image_path):
    """사진 경로를 받아 판독 이름(result)과 설명(detail)을 딕셔너리로 반환한다.

    첫 번째로 검출한 손의 관절점을 사용한다. 손을 찾지 못하면
    '판독 불가'와 그 이유를 반환한다.
    """
    image = load_photo(image_path)
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
    )
    # 사진 한 장을 분석하고, with 블록이 끝나면 검출기의 자원을 정리한다.
    with vision.HandLandmarker.create_from_options(options) as detector:
        result = detector.detect(image)

    if not result.hand_landmarks:
        return {"result": "판독 불가", "detail": "사진에서 손을 찾지 못했습니다."}

    count = count_fingers(result.hand_landmarks[0])
    # 등록된 손가락 개수에 해당하는 이름을 찾고, 없으면 '모름'을 사용한다.
    shape = SHAPES.get(count, "모름")
    return {"result": shape, "detail": f"펴진 손가락 {count}개 (엄지 제외)"}


def read_records():
    """CSV의 각 줄을 time, camera, value 키가 있는 딕셔너리로 읽어 반환한다."""
    rows = []
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as csv_file:
        for fields in csv.reader(csv_file):
            row = {
                "time": fields[0],
                "camera": fields[1],
                "value": fields[2],
            }
            rows.append(row)
    return rows


def save_event(result):
    """판독 이름을 받아 현재 시각과 실습용 카메라 이름표와 함께 기록한다."""
    # 파일 열기 모드 "a"는 기존 기록 뒤에 내용을 추가한다.
    with CSV_PATH.open("a", newline="", encoding="utf-8-sig") as csv_file:
        csv.writer(csv_file).writerow([time.strftime("%H:%M:%S"), "cam1", result])


if not CSV_PATH.exists():
    CSV_PATH.touch()
