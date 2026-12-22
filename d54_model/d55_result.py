# d55_result.py : YOLO 결과 객체를 열어 보고, 찾은 것을 종류별로 센다 (D55 2교시)
from ultralytics import YOLO
from ultralytics.utils import ASSETS  # ultralytics 가 함께 설치한 샘플 사진 폴더
from pathlib import Path

# parents[0] 은 d54_model, parents[1] 은 flask 프로젝트 폴더. 모델은 flask/models/ 에 둔다
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "yolo26n.pt"
# 그 자리에 없으면 이름만 넘긴다. ultralytics 가 실행 폴더에서 찾고, 없으면 내려받는다
model = YOLO(str(MODEL_PATH) if MODEL_PATH.is_file() else MODEL_PATH.name)
result = model(ASSETS / "bus.jpg", verbose=False)[0]  # 사진 한 장을 보고, 첫 결과를 꺼낸다

print("찾은 개수:", len(result.boxes))
print("종류 번호들:", result.boxes.cls)
print("번호와 이름 짝:", result.names[0], result.names[5])

counts = {}  # 종류 -> 몇 개
for number in result.boxes.cls:
    label = result.names[int(number)]
    if label in counts:
        counts[label] += 1
    else:
        counts[label] = 1
print("종류별 개수:", counts)
