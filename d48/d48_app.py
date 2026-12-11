"""D48 Flask 예제의 화면과 URL을 연결한다."""

# Flask 앱, 템플릿 렌더링 함수, 그리고 가져오는 경우 현재 HTTP 요청 객체를 사용한다.
from flask import Flask, render_template

# D48 분석기에서 CSV 기록을 읽는 함수를 가져온다.
from d48.d48_analyzer import read_records
# D48 실습의 고정 판독값을 반환하는 함수를 가져온다.
from d48_analyzer import analyze

# __name__을 넘겨 Flask가 앱 위치와 템플릿 검색 위치를 정하도록 한다.
app = Flask(__name__)

# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route('/')
def index():
    """홈 화면을 렌더링한다.

    index.html에 title을 전달해 페이지 제목을 표시한다.
    """
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template(
        "index.html", title="핫하핫")

# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route('/about')
def about():
    """앱 소개 페이지의 HTML을 반환한다.

    about.html에 title을 전달해 화면 제목을 표시한다.
    """
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template(
        "about.html", title="하핫하")

# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route('/result')
def result():
    """고정 예시 판독 결과를 보여 준다.

    analyze()의 딕셔너리를 result.html의 data로 전달한다.
    """
    # 고정 판독 결과 딕셔너리를 받아 템플릿에서 data로 사용할 준비를 한다.
    data = analyze()
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template(
        "result.html", title="히이하", data=data)

# 브라우저가 이 URL로 요청하면 Flask가 바로 아래 함수를 호출한다.
@app.route('/recodes')
def recodes():
    """D48의 기록 페이지를 보여 준다.

    CSV에서 읽은 행을 recodes.html에 rows로 전달한다.
    """
    # CSV를 읽어 템플릿이 반복해서 표시할 행 목록을 만든다.
    rows = read_records()
    # 템플릿에 이름 붙인 값을 넘겨 HTML 응답을 만든다.
    return render_template("recodes.html", title="호이잇", rows=rows)


# 5001번 포트에서 디버그 모드로 개발 서버를 시작한다.
app.run(debug=True, port=5001)
