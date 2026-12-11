"""사진을 받아 손 모양 판독 결과와 기존 기록을 보여 주는 Flask 앱."""

# 사진 바이트를 HTML에 넣을 수 있는 Base64 바이트로 바꾼다.
from base64 import b64encode
# 파일과 폴더 경로를 Path 객체로 다룬다.
from pathlib import Path
# 요청별 임시 폴더를 만들고 작업이 끝나면 자동으로 정리한다.
from tempfile import TemporaryDirectory

# Flask 앱, 템플릿 렌더링 함수, 그리고 가져오는 경우 현재 HTTP 요청 객체를 사용한다.
from flask import Flask, render_template, request

# D50에서 사진 입력 오류와 판독 및 기록 조회에 사용할 이름을 가져온다.
from d50_analyzer import InvalidPhoto, analyze, read_records

# __name__을 넘겨 Flask가 앱 위치와 템플릿 검색 위치를 정하도록 한다.
app = Flask(__name__)
# 사진과 폼 정보를 포함한 요청 본문 크기를 5 MiB로 제한한다.
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
# 앱 파일 옆 uploads 폴더를 임시 업로드 작업의 상위 폴더로 사용한다.
UPLOAD_DIR = Path(__file__).with_name("uploads")
# 파일 이름 검사에 허용할 확장자를 집합에 담는다.
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png"}


# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route("/")
def home():
    """홈 화면의 HTML을 반환한다.

    템플릿에 title을 전달한다. 홈 링크로 업로드, 결과, 기록 화면에 접근할 수 있다.
    """
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template("index.html", title="내 AI 판독 페이지")


# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route("/about")
def about():
    """앱 소개 페이지의 HTML을 반환한다.

    about.html에 title을 전달해 화면 제목을 표시한다.
    """
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template("about.html", title="이 페이지는 무엇인가")


# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route("/records")
def records():
    """CSV의 기존 기록을 표로 보여 준다.

    read_records()가 반환한 딕셔너리 목록을 records.html의 rows로 넘긴다.
    """
    # CSV를 읽어 템플릿이 반복해서 표시할 행 목록을 만든다.
    rows = read_records()
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template("records.html", title="기록 보기", rows=rows)


# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route("/upload")
def upload():
    """사진 선택 및 제출 폼을 보여 준다.

    폼은 선택한 사진을 image 필드에 담아 POST /result로 전송한다.
    """
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template("upload.html", title="사진 올리기")


# 요청을 읽다가 크기 제한에 걸리면 Flask가 바로 아래 함수로 오류를 처리한다.
@app.errorhandler(413)
def too_large(error):
    """요청 크기 제한을 넘겼을 때 업로드 화면을 다시 보여 준다.

    error는 Flask가 넘기는 요청 크기 예외다. 응답은 오류 안내 HTML과 상태 코드 413이다.
    """
    # 템플릿에서 error 값으로 표시할 설명 문구를 준비한다.
    message = "사진이 포함된 요청은 5 MiB 이하여야 합니다. 더 작은 사진을 골라 주세요."
    # 업로드 폼에 오류 문구를 넘기고 요청이 너무 크다는 HTTP 413을 반환한다.
    return render_template("upload.html", title="사진 올리기", error=message), 413


# 같은 /result 주소에 GET과 POST를 모두 연결한다. 요청 방식은 함수 안에서 확인한다.
@app.route("/result", methods=["GET", "POST"])
def result():
    """GET /result는 안내 화면을, POST /result는 제출한 사진의 판독 결과를 반환한다.

    POST는 image 필드의 파일을 검사하고 임시 저장해 분석한다. 입력 오류는 HTTP 400으로 응답한다.
    원본 사진도 브라우저에서 표시할 수 있도록 데이터 주소를 만든다. 결과 템플릿의 data에는 판독 이름과 설명을 전달한다.
    """
    # 주소창이나 링크로 들어온 GET은 사진 없이 결과 안내를 보여 준다.
    if request.method == "GET":
        # title만 전달한다. data가 없으므로 결과 템플릿에서 업로드 안내가 표시된다.
        return render_template("result.html", title="판독 결과")

    # get()은 업로드 양식의 image 파일을 가져오고, 없으면 None을 준다.
    photo = request.files.get("image")
    # 파일을 받지 못했거나 파일 이름이 비어 있으면 응답을 여기서 끝낸다.
    if not photo or not photo.filename:
        # 템플릿에서 error 값으로 표시할 설명 문구를 준비한다.
        message = "사진 파일을 선택해 주세요."
        # 업로드 폼에 오류 문구를 넘기고 잘못된 요청을 뜻하는 HTTP 400을 반환한다.
        return render_template("upload.html", title="사진 올리기", error=message), 400

    # suffix로 확장자를 꺼내고 lower()로 소문자로 바꾼다.
    if Path(photo.filename).suffix.lower() not in PHOTO_SUFFIXES:
        # 템플릿에서 error 값으로 표시할 설명 문구를 준비한다.
        message = "JPG 또는 PNG 사진을 골라 주세요."
        # 업로드 폼에 오류 문구를 넘기고 잘못된 요청을 뜻하는 HTTP 400을 반환한다.
        return render_template("upload.html", title="사진 올리기", error=message), 400

    # mkdir()는 폴더를 만들고, 이미 있으면 그대로 사용한다.
    UPLOAD_DIR.mkdir(exist_ok=True)
    # 아래 작업에서 발생하는 특정 예외를 뒤의 except에서 처리한다.
    try:
        # TemporaryDirectory()가 만든 폴더는 블록이 끝나면 자동으로 지워진다.
        with TemporaryDirectory(dir=UPLOAD_DIR) as folder:
            # Path의 / 연산자로 임시 폴더 안의 photo 파일 경로를 만든다.
            image_path = Path(folder) / "photo"
            photo.save(image_path)  # 업로드 파일을 이 경로에 저장한다.
            data = analyze(image_path)  # 판독 결과와 설명을 받는다.
            image_bytes = image_path.read_bytes()  # 삭제 전에 사진 데이터를 읽는다.
    # 분석기가 사진 입력 오류를 알리면 그 예외를 error 변수로 받는다.
    except InvalidPhoto as error:
        # 업로드 폼에 오류 문구를 넘기고 잘못된 요청을 뜻하는 HTTP 400을 반환한다.
        return render_template("upload.html", title="사진 올리기", error=str(error)), 400

    # startswith()로 PNG의 시작 바이트를 검사한다.
    media_type = "image/png" if image_bytes.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg"
    # b64encode()로 사진을 Base64로 바꾸고 decode()로 문자열을 만든다.
    encoded_image = b64encode(image_bytes).decode("ascii")
    # 이미지 형식과 Base64 문자열을 조합해 브라우저의 img 요소에서 쓸 데이터 주소를 만든다.
    image_src = f"data:{media_type};base64,{encoded_image}"
    # render_template()은 넘겨받은 값을 진자 템플릿에 넣어 HTML을 만든다.
    return render_template("result.html", title="판독 결과", data=data, image_src=image_src)


# 이 파일을 직접 실행한 경우에만 아래의 개발 서버를 시작한다.
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)  # 이 컴퓨터의 5050번 포트에서 실행한다.
