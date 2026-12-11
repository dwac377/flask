"""사진 업로드, 손 모양 판독, CSV 기록 조회를 연결하는 Flask 앱."""
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, render_template, request

from d51_analyzer import InvalidPhoto, analyze, read_records, save_event

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
UPLOAD_DIR = Path(__file__).with_name("uploads")
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png"}


@app.route("/")
def home():
    """홈 화면을 보여 준다. 여기서 업로드, 결과, 기록 화면으로 이동할 수 있다."""
    return render_template("index.html", title="내 AI 판독 페이지")


@app.route("/about")
def about():
    """서비스의 용도를 설명하는 안내 화면을 보여 준다."""
    return render_template("about.html", title="이 페이지는 무엇인가")


@app.route("/records")
def records():
    """CSV 기록을 읽어 기록 화면의 표에 표시할 행으로 전달한다."""
    rows = read_records()
    return render_template("records.html", title="기록 보기", rows=rows)


@app.route("/upload")
def upload():
    """사진을 선택해 POST /result로 제출하는 폼을 보여 준다."""
    return render_template("upload.html", title="사진 올리기")


@app.errorhandler(413)
def too_large(error):
    """Flask가 요청 크기 제한을 넘겼을 때 업로드 화면에 413 오류를 표시한다."""
    message = "사진이 포함된 요청은 5 MiB 이하여야 합니다. 더 작은 사진을 골라 주세요."
    return render_template("upload.html", title="사진 올리기", error=message), 413


@app.route("/result", methods=["GET", "POST"])
def result():
    """GET이면 결과 안내를 보여 주고, POST이면 받은 사진을 판독한다.

    POST에서는 사진을 검사하고 임시 파일로 저장한 뒤 분석한다.
    화면에는 판독 결과와 설명을 넘기고, 손을 찾은 경우에만 CSV에 기록한다.
    """
    if request.method == "GET":
        return render_template("result.html", title="판독 결과")

    # 업로드 폼의 name="image"에 대응하는 파일을 꺼낸다. 항목이 없으면 None이다.
    photo = request.files.get("image")

    if not photo or not photo.filename:
        message = "사진 파일을 선택해 주세요."
        return render_template("upload.html", title="사진 올리기", error=message), 400

    # suffix는 파일명 끝의 확장자다. 소문자로 바꿔 .JPG 같은 이름도 비교한다.
    if Path(photo.filename).suffix.lower() not in PHOTO_SUFFIXES:
        message = "JPG 또는 PNG 사진을 골라 주세요."
        return render_template("upload.html", title="사진 올리기", error=message), 400

    # 업로드 폴더를 준비한다. 이미 있으면 그대로 사용한다.
    UPLOAD_DIR.mkdir(exist_ok=True)
    try:
        # with 블록을 벗어나면 임시 폴더와 그 안의 사진이 삭제된다.
        with TemporaryDirectory(dir=UPLOAD_DIR) as folder:
            image_path = Path(folder) / "photo"
            # save()는 받은 파일의 내용을 지정한 경로에 쓰고, analyze()는 그 파일을 읽는다.
            photo.save(image_path)
            data = analyze(image_path)
    except InvalidPhoto as error:
        return render_template("upload.html", title="사진 올리기", error=str(error)), 400

    if data["result"] != "판독 불가":
        save_event(data["result"])

    # Jinja의 {% if data %}에서 사용할 판독 결과와 설명을 템플릿에 넘긴다.
    return render_template("result.html", title="판독 결과", data=data)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
