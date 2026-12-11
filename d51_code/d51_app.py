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

    """ 
        라우팅 경로에 의해 처음 페이지에 접속하게 되면 get 방식을 통해 응답받는다
        따라서 함수는 하단의 조건문을 통과하고 return을 만나 페이지를 랜더링하고 함수가 끝나게 된다
    """
    if request.method == "GET":
        return render_template("result.html", title="판독 결과")

    """
        result 페이지에서 사진 업로드를 클릭하면 upload 페이지가 랜더링된다
        해당 페이지에서 사진을 올리고 판독하기를 클릭하면 http 메서드가 form 태그에 의해 post로 변경되어
        사진과 함꼐 result로 제출된다 (uplode.html 참고)
    """

    # 업로드 폼에서 name="image"에 대응하는 파일을 꺼낸다,
    # 이미지 파일은 키 밸류 형태로 FileStorage 객체에 저장되어 있다.
    photo = request.files.get("image")


    # 전송된 이미지 파일의 양식을 조사한다, 사진이 실제로 업로드되었는지, 업로드한 파일의 확장자를 판독한다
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
        """
            .with 블록을 벗어나면 임시 폴더와 그 안의 사진이 삭제된다.
            함수 TemporaryDirectory()는 파일을 저장할 임시 폴더를 만들고 
            as folder는 폴더가 생성된 경로를 참조하는 folder 변수를 만든다
        """
        with TemporaryDirectory(dir=UPLOAD_DIR) as folder:
            """
                임시 폴더 경로를 파이썬의 Path 객체로 만들고 파일 경로 photo를 붙인다
                실제로 저장되는 파일의 이름과 무관하게 서버는 파일을 photo로 읽는다
            """
            image_path = Path(folder) / "photo"
            """ 
                save()는 받은 파일의 내용을 지정한 경로에 쓴다, 여기서 photo는 70번 라인에서 초기화된
                이미지가 저장된 FileStorage 객체에서 "image"를 키 값으로 가지는 이미지를 참조한다
                즉 photo를 image_path 경로에 저장한다.                
            """
            photo.save(image_path)
            """ 
                위 코드를 통해 정의된 파일 경로를 analyze 함수에 넘겨줘 일을 시키고 data에 반환받는다
                d51_analyzer 참고    
            """
            data = analyze(image_path)
    except InvalidPhoto as error:
        return render_template("upload.html", title="사진 올리기", error=str(error)), 400

    if data["result"] != "판독 불가":
        save_event(data["result"])

    # Jinja의 {% if data %}에서 사용할 판독 결과와 설명을 템플릿에 넘긴다.
    return render_template("result.html", title="판독 결과", data=data)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
