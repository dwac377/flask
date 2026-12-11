"""사진 속 손 모양을 판독하고 기존 CSV 기록을 읽는다."""

# 파이썬 표준 라이브러리에서 CSV 행을 읽고 쓰는 기능을 가져온다.
import csv
# 파일과 폴더 경로를 Path 객체로 다룬다.
from pathlib import Path

# MediaPipe 이미지 객체를 만드는 데 사용할 모듈이다.
import mediapipe as mp
# 이미지의 픽셀을 숫자 배열로 변환하는 데 사용한다.
import numpy as np
# 모델 경로 설정과 손 관절점 검출 기능을 가져온다.
from mediapipe.tasks.python import BaseOptions, vision
# 사진 파일을 열고 촬영 방향과 색상 형식을 맞추는 Pillow 도구를 가져온다.
from PIL import Image, ImageOps

# with_name()은 현재 파일과 같은 폴더 안에서 파일명만 바꾼 경로를 만든다.
CSV_PATH = Path(__file__).with_name("events.csv")
# 분석기 옆의 손 관절점 모델 파일 경로를 만든다.
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
# 가로와 세로를 곱한 전체 픽셀 수의 상한이다.
MAX_PIXELS = 12_000_000
# 각 쌍은 검지부터 새끼손가락까지의 (끝 번호, 비교할 마디 번호)다.
FINGER_PAIRS = [(8, 6), (12, 10), (16, 14), (20, 18)]
# 펴진 손가락 개수를 판독 화면에 보여 줄 이름에 연결한다.
SHAPES = {0: "바위", 2: "가위", 4: "보"}


class InvalidPhoto(ValueError):
    """열거나 읽을 수 없는 사진에 대한 입력 오류."""


def load_photo(image_path):
    """사진 경로를 받아 MediaPipe 이미지로 반환한다.

    Pillow로 JPEG·PNG를 열고 픽셀 수를 검사한 뒤 촬영 방향과 RGB 형식을 맞춘다.
    크기 제한을 넘기거나 파일을 읽을 수 없으면 InvalidPhoto를 발생시킨다.
    """
    # 아래 작업에서 발생하는 특정 예외를 뒤의 except에서 처리한다.
    try:
        # open()은 지정한 경로를 읽어 Pillow 이미지 객체로 열어 준다.
        with Image.open(image_path, formats=("JPEG", "PNG")) as photo:
            # 가로 × 세로로 전체 픽셀 수를 계산해 허용 한도와 비교한다.
            if photo.width * photo.height > MAX_PIXELS:
                # Flask 쪽에서 사용자에게 보여 줄 문구와 함께 사진 입력 오류를 전달한다.
                raise InvalidPhoto("사진의 픽셀 수가 1,200만 이하여야 합니다.")
            # exif_transpose()로 촬영 방향을 반영하고 convert()로 RGB로 바꾼다.
            rgb = ImageOps.exif_transpose(photo).convert("RGB")
    # Pillow가 이미지의 픽셀 수를 너무 크다고 판단하면 여기서 예외를 받는다.
    except Image.DecompressionBombError as error:
        # Flask 쪽에서 사용자에게 보여 줄 문구와 함께 사진 입력 오류를 전달한다.
        raise InvalidPhoto("사진의 픽셀 수가 1,200만 이하여야 합니다.") from error
    # 파일을 열거나 사진 데이터를 해석할 수 없으면 여기서 예외를 받는다.
    except OSError as error:
        # Flask 쪽에서 사용자에게 보여 줄 문구와 함께 사진 입력 오류를 전달한다.
        raise InvalidPhoto("사진을 읽을 수 없습니다. JPG 또는 PNG 사진을 골라 주세요.") from error
    # asarray()로 픽셀 배열을 만들고 mp.Image()에 모델 입력으로 넘긴다.
    return mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(rgb))
ㅋ

def count_fingers(hand):
    """손 한 개의 관절점 목록을 받아 펴진 손가락의 개수를 반환한다.

    검지부터 새끼까지 끝점과 마디의 y를 비교해 0부터 4까지 센다.
    """
    # 펴진 것으로 판단한 손가락 수를 0에서 시작한다.
    count = 0
    # 각 번호 쌍을 tip과 joint에 나눠 담고 손가락 하나씩 비교한다.
    for tip, joint in FINGER_PAIRS:
        # 이미지의 y는 아래로 갈수록 커진다. 끝의 y가 작으면 끝이 마디보다 위에 있다.
        if hand[tip].y < hand[joint].y:
            # 지금 비교한 손가락이 펴진 조건에 맞으므로 개수를 하나 늘린다.
            count += 1
    # 검지부터 새끼손가락까지 센 최종 개수를 호출한 쪽에 돌려준다.
    return count


def analyze(image_path):
    """사진 경로를 받아 result와 detail을 담은 딕셔너리를 반환한다.

    첫 번째로 찾은 손의 펴진 손가락 수로 판독한다. 손이 없으면 판독 불가와 설명을 반환한다.
    """
    # 경로에서 사진을 읽고 검출기 입력으로 사용할 MediaPipe 이미지를 받는다.
    image = load_photo(image_path)
    # 모델 파일을 지정하고 사진 한 장에서 손 한 개를 찾도록 설정한다.
    options = vision.HandLandmarkerOptions(
        # Path 객체를 문자열로 변환해 모델 파일의 위치를 알려 준다.
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        # 동영상이나 스트림 처리 대신 사진 한 장을 처리하는 모드로 설정한다.
        running_mode=vision.RunningMode.IMAGE,
        # 사진 한 장에서 찾을 손의 최대 개수를 하나로 제한한다.
        num_hands=1,
    )
    # create_from_options()로 검출기를 만들고 블록 끝에서 정리한다.
    with vision.HandLandmarker.create_from_options(options) as detector:
        result = detector.detect(image)  # 사진에서 손 관절점을 찾는다.

    # 검출된 손의 관절점 목록이 비어 있으면 손을 찾지 못한 것이다.
    if not result.hand_landmarks:
        # 템플릿에서 사용할 판독 이름과 설명을 두 키로 묶어 반환한다.
        return {"result": "판독 불가", "detail": "사진에서 손을 찾지 못했습니다."}

    # 인덱스 0으로 첫 번째 손의 관절점을 꺼내 펴진 손가락 수를 계산한다.
    count = count_fingers(result.hand_landmarks[0])
    shape = SHAPES.get(count, "모름")  # 개수에 맞는 이름이 없으면 모름을 쓴다.
    # 템플릿에서 사용할 판독 이름과 설명을 두 키로 묶어 반환한다.
    return {"result": shape, "detail": f"펴진 손가락 {count}개 (엄지 제외)"}


def read_records():
    """CSV를 읽어 기록 딕셔너리의 목록으로 반환한다.

    각 딕셔너리의 키는 time, camera, value이며 값은 CSV에서 읽은 문자열이다.
    """
    # CSV에서 읽을 모든 기록을 담을 빈 목록을 준비한다.
    rows = []
    # CSV를 열어 utf-8-sig로 BOM을 처리하고 newline=""으로 줄바꿈 처리를 csv 모듈에 맡긴다.
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as csv_file:
        # reader()는 CSV 한 행을 읽을 때마다 열 값의 목록을 돌려준다.
        for fields in csv.reader(csv_file):
            # 열 순서로 받은 데이터를 템플릿에서 이름으로 꺼낼 수 있게 딕셔너리로 만든다.
            row = {
                # 첫 번째 열은 기록 시각이다.
                "time": fields[0],
                # 두 번째 열은 카메라 이름표다.
                "camera": fields[1],
                # 세 번째 열은 판독값이다.
                "value": fields[2],
            }
            rows.append(row)  # 읽은 기록을 목록 끝에 추가한다.
    # 모든 행의 딕셔너리를 담은 목록을 호출한 쪽에 돌려준다.
    return rows
