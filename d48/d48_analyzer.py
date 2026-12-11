"""D48 화면 확인용 판독 결과와 CSV 기록을 제공한다."""

# 파이썬 표준 라이브러리에서 CSV 행을 읽고 쓰는 기능을 가져온다.
import csv
# 파일과 폴더 경로를 Path 객체로 다룬다.
from pathlib import Path

# __file__은 이 파이썬 파일의 경로다. 같은 폴더의 events.csv를 가리킨다.
CSV_PATH = Path(__file__).with_name("events.csv")

def analyze():

    """D48 화면 확인용 판독 딕셔너리를 반환한다.

    인수 없이 호출하며 result에는 고정된 판독 이름, detail에는 고정된 설명이 들어 있다.
    """
    # 템플릿에서 사용할 판독 이름과 설명을 두 키로 묶어 반환한다.
    return {"result": "보", "detail": "펴진 손가락"}

def read_records():

    """CSV를 읽어 기록 딕셔너리의 목록으로 반환한다.

    각 딕셔너리의 키는 time, camera, value이며 값은 CSV에서 읽은 문자열이다.
    """
    # CSV에서 읽을 모든 기록을 담을 빈 목록을 준비한다.
    rows = []
    # CSV를 열어 utf-8-sig로 BOM을 처리하고 newline=""으로 줄바꿈 처리를 csv 모듈에 맡긴다.
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as csv_file:
        # csv.reader()가 한 행의 열 값을 문자열 목록으로 나눠 fields에 준다.
        for fields in csv.reader(csv_file):

            # 열 순서로 받은 데이터를 템플릿에서 이름으로 꺼낼 수 있게 딕셔너리로 만든다.
            row = {
                # 첫 번째 열은 기록 시각이다.
                "time": fields[0],
                # 두 번째 열은 카메라 이름표다.
                "camera": fields[1],
                # 세 번째 열은 판독값이다.
                "value": fields[2]
            }
            # 완성한 한 행을 목록 맨 뒤에 붙인다.
            rows.append(row)

    # 모든 행의 딕셔너리를 담은 목록을 호출한 쪽에 돌려준다.
    return rows

# 모듈을 불러올 때 기록 파일이 없으면 아래 줄에서 빈 파일을 준비한다.
if not CSV_PATH.exists():
    # 빈 문자열을 써서 첫 실행에 사용할 기록 파일을 준비한다.
    CSV_PATH.write_text("", encoding="utf-8-sig")