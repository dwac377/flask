from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, render_template, request, jsonify

from d51_analyzer import InvalidPhoto, analyze, read_records, save_event

app = Flask(__name__)
app.json.ensure_ascii = False
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
UPLOAD_DIR = Path(__file__).with_name("uploads")
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png"}

# 라우팅, 해당 경로로 접속시 index.html을 반환
@app.route("/")

def home():
    return render_template("index.html", title="내 AI 판독 페이지")


@app.route("/about")
def about():
    return render_template("about.html", title="이 페이지는 무엇인가")


@app.route("/records")
def records():
    rows = read_records()
    return render_template("records.html", title="기록 보기", rows=rows)


@app.route("/upload")
def upload():
    return render_template("upload.html", title="사진 올리기")


def analyze_upload():
    # 플라스크 파일 객체에서 키 값이 "image"인 파일 참조
    photo = request.files.get("image")
    # 파일 조건 검사
    if not photo or not photo.filename:
        message = "사진 파일을 선택해 주세요."
        raise InvalidPhoto(message)
    # suffix.lower 접미사 소문자 전환, 확장자 검사
    if Path(photo.filename).suffix.lower() not in PHOTO_SUFFIXES:
        message = "JPG 또는 PNG 사진을 골라 주세요."
        raise InvalidPhoto(message)
    # 디렉토리 생성, 있으면 통과
    UPLOAD_DIR.mkdir(exist_ok=True)
    # 위에서 만든 디렉토리(dir=UPLOAD_DIR)에 임시 디렉토리 folder생성
    with TemporaryDirectory(dir=UPLOAD_DIR) as folder:
        # Path는 pathlib 모듈의 클래스로 파일, 폴더 경로를 다룬다
        # folder 문자열 경로를 객체로 생성, 저장되는 파일명을 "photo"로 지정
        image_path = Path(folder) / "photo"
        # 만들어진 경로 객체에 이미지 파일 저장.
        photo.save(image_path)
        # 모듈 analyzer의 함수 analyze에 설정한 경로를 전달하여 로직 처리후 반환
        # analyze는 key/value형태로 딕셔너리 반환
        return analyze(image_path)


@app.errorhandler(413)
def too_large(error):
    message = "사진이 포함된 요청은 5 MiB 이하여야 합니다. 더 작은 사진을 골라 주세요."
    if request.endpoint == "api_analyze":
        return jsonify(error = message), 413
    return render_template("upload.html", title="사진 올리기", error=message), 413


@app.route("/result", methods=["GET", "POST"])
def result():
    # http 메서드가 get이라면 result.html 랜더링 후 종료
    if request.method == "GET":
        return render_template("result.html", title="판독 결과")
    # http 메서드가 post라면 하단의 코드 실행
    try:
        data = analyze_upload()

    except InvalidPhoto as error:
        return render_template("upload.html", title="사진 올리기", error=str(error)), 400

    if data["result"] != "판독 불가":
        save_event(data["result"])

    # data에는 analyze_upload의 반환 값이 들어가 있음 analyze_upload는 analyze를 반환받음
    # 데이터 흐름 analyze_upload(경로 설정) -> analyze(이미지 분석, 결과 값 반환) -> result.html(data 쓸수 있음)
    return render_template("result.html", title="판독 결과", data=data)

@app.route("/api/records")
def api_records():
    records = []
    # read_records()는 csv 파일의 데이터를 딕셔너리로 반환하는 함수
    for row in read_records():
    # 반환 받은 딕셔너리를 다시 records에 차곡차곡 담기
        records.append({
            "time" : row["time"],
            "camera" : row["camera"],
            "result" : row["value"],
        })
    # json포맷으로 변환 후 반환
    return jsonify(records)

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    try:
        data = analyze_upload()
    except InvalidPhoto as error:
        return jsonify(error=str(error)), 413
    return jsonify(data), 200

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
