"""사진을 받아 손 모양 판독 결과와 기존 기록을 보여 주는 Flask 앱."""

from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, render_template, request

from d50_analyzer import InvalidPhoto, analyze, read_records

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
UPLOAD_DIR = Path(__file__).with_name("uploads")
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png"}


@app.route("/")
def home():
    """index.html을 HTML 응답으로 만들어 첫 화면을 보여 준다."""
    return render_template("index.html", title="내 AI 판독 페이지")


@app.route("/about")
def about():
    """about.html에 제목을 넘겨 앱 소개 화면을 보여 준다."""
    return render_template("about.html", title="이 페이지는 무엇인가")


@app.route("/records")
def records():
    """CSV 기록 목록을 records.html에 넘겨 표로 보여 준다."""
    rows = read_records()
    return render_template("records.html", title="기록 보기", rows=rows)


@app.route("/upload")
def upload():
    """upload.html을 열어 사진 선택과 제출 양식을 보여 준다."""
    return render_template("upload.html", title="사진 올리기")


@app.errorhandler(413)
def too_large(error):
    """업로드 요청이 5 MiB를 넘으면 안내 문구와 413을 반환한다."""
    message = "사진이 포함된 요청은 5 MiB 이하여야 합니다. 더 작은 사진을 골라 주세요."
    return render_template("upload.html", title="사진 올리기", error=message), 413


@app.route("/result", methods=["GET", "POST"])
def result():
    """GET은 결과 화면을 열고 POST는 사진을 판독해 결과와 함께 보여 준다."""
    if request.method == "GET":
        return render_template("result.html", title="판독 결과")

    # get()은 업로드 양식의 image 파일을 가져오고, 없으면 None을 준다.
    photo = request.files.get("image")
    if not photo or not photo.filename:
        message = "사진 파일을 선택해 주세요."
        return render_template("upload.html", title="사진 올리기", error=message), 400

    # suffix로 확장자를 꺼내고 lower()로 소문자로 바꾼다.
    if Path(photo.filename).suffix.lower() not in PHOTO_SUFFIXES:
        message = "JPG 또는 PNG 사진을 골라 주세요."
        return render_template("upload.html", title="사진 올리기", error=message), 400

    # mkdir()는 폴더를 만들고, 이미 있으면 그대로 사용한다.
    UPLOAD_DIR.mkdir(exist_ok=True)
    try:
        # TemporaryDirectory()가 만든 폴더는 블록이 끝나면 자동으로 지워진다.
        with TemporaryDirectory(dir=UPLOAD_DIR) as folder:
            image_path = Path(folder) / "photo"
            photo.save(image_path)  # 업로드 파일을 이 경로에 저장한다.
            data = analyze(image_path)  # 판독 결과와 설명을 받는다.
            image_bytes = image_path.read_bytes()  # 삭제 전에 사진 데이터를 읽는다.
    except InvalidPhoto as error:
        return render_template("upload.html", title="사진 올리기", error=str(error)), 400

    # startswith()로 PNG의 시작 바이트를 검사한다.
    media_type = "image/png" if image_bytes.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg"
    # b64encode()로 사진을 Base64로 바꾸고 decode()로 문자열을 만든다.
    encoded_image = b64encode(image_bytes).decode("ascii")
    image_src = f"data:{media_type};base64,{encoded_image}"
    # render_template()은 넘겨받은 값을 진자 템플릿에 넣어 HTML을 만든다.
    return render_template("result.html", title="판독 결과", data=data, image_src=image_src)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)  # 이 컴퓨터의 5050번 포트에서 실행한다.
