
import time
from pathlib import Path

import cv2
from flask import Flask, Response, render_template

# Flask는 현재 모듈 이름(__name__)을 바탕으로 템플릿 등을 찾는다.
app = Flask(__name__)
# __file__은 이 파일의 경로다. parent로 상위 폴더를 찾고 /로 경로를 이어 붙인다.
VIDEO_PATH = Path(__file__).parent / 'assets' / 'video.mp4'

# capture는 열린 동영상에서 화면 한 장(프레임)씩 읽어 오는 객체다.
def video_frames(capture):
    fps = capture.get(cv2.CAP_PROP_FPS)
    # 영상을 다 읽거나 변환에 실패해 break를 만날 때까지 반복한다.
    while True:
        # ok에는 읽기 성공 여부가, frame에는 읽어 온 화면이 담긴다.
        ok, frame = capture.read()

        if not ok:
            break

        # 한 장을 JPEG로 압축한다. encoded는 성공 여부이고 buffer는 압축한 데이터다.
        encoded, buffer = cv2.imencode('.jpg', frame)

        if not encoded:
            break

        # 압축한 데이터를 브라우저에 보낼 바이트 형태로 바꾼다.
        jpeg = buffer.tobytes()
        # JPEG의 바이트 수를 Content-Length에 적고 이 안내 문구도 바이트로 바꾼다.
        length = f"Content-Length: {len(jpeg)}\r\n".encode("ascii")
        # yield로 한 장 분량을 건넨 뒤, Flask가 다음 장을 요구하면 멈춘 자리에서 이어 간다.
        yield (
            # b는 바이트를 뜻한다. --frame은 새 이미지의 시작을 알리고 \r\n은 줄을 바꾼다.
            b"--frame\r\n"
            # 이미지 형식과 크기를 차례로 알려 준다.
            b"Content-Type: image/jpeg\r\n"
            + length
            # 빈 줄로 안내 문구와 실제 JPEG 데이터를 구분한다.
            + b"\r\n"
            + jpeg
            # 이미지 뒤에서 줄을 바꿔 다음 구분선을 준비한다.
            + b"\r\n"
        )

        # FPS를 알 때만 기다린다. 예를 들어 25 FPS이면 1/25초(0.04초)를 쉰다.
        if fps > 0:
            time.sleep(1 / fps)

    # 반복이 끝나면 일반 구분선을 한 번 더 보낸다. 종료 구분선은 --frame--이다.
    yield (b'--frame\r\n')

"""
함수 video를 통해 받은 변수 capture는 VideoCapture 객체를 참조한다
따라서 capture.read()를 통해 영상의 프레임을 한장씩 따와 while문을 통해 가공한다
프레임은 브라우저에서 읽을 수 있는 jepg로 인코딩되어 송출되며 이를 MJPEG 스트리밍라고 한다,
이후 한 이미지의 크기를 구해 알려준다.

yield는 값 하나를 건내고 함수의 실행을 다음 요청이 들어올때 까지 잠시 정지시키는 파이썬 문법이다
yield가 포함된 함수는 generator객체를 만들어낸다 이 객체는 yield에서 만들어진 값을 전달하고 다음 요청이 들어오면
함수를 재개한다 즉 각 프레임을 하나씩 순차적으로 송출할 수 있게 되며 이를 통해 영상이 보여지게 된다.

프레임의 연속적으로 뿌려 영상을 송출함에 있어 하나의 이미지가 완전히 송출되었는 지를 판단해
다음 이미지를 뿌려줘야 한다 video()의 mimetype="multipart/x-mixed-replace; boundary=frame"를 통해
"--frame" 문자열을 기준으로 각 프레임을 구분하게 된다
 
time.sleep(1 / fps) capture.read()는 가능한 빨리 프레임을 읽는다 따라서 fps에 따라 송출의 속도를 조절해
영상의 속도를 원본 영상의 속도와 비슷하게 맞춘다 예를 들어 원본 영상이 30fps이라면 1 / 30초로 나눠 각 이미지 송출마다
33밀리초 동안 멈춘다.
"""


# 브라우저가 첫 화면(/)을 요청하면 Flask가 home 함수를 실행한다.
@app.route("/")
def home():
    # 브라우저는 index.html의 img 태그를 읽고 /video에 영상을 요청한다.
    return render_template("index.html")

# /video 요청을 받으면 아래 함수가 영상 응답을 준비한다.
@app.route("/video")
def video():
    # 지정한 위치에 파일이 없으면 안내 문구를 보내고 함수를 끝낸다.
    if not VIDEO_PATH.is_file():
        return "제공된 영상을 넣으라!"

    # 파일 경로를 문자열로 바꿔 OpenCV로 동영상을 연다.
    capture = cv2.VideoCapture(str(VIDEO_PATH))
    # 파일이 있어도 열리지 않으면 사용한 자원을 정리하고 문구를 보낸다.
    if not capture.isOpened():
        capture.release()
        return "뭐야 이건?"

    # Flask가 한 응답 안에서 JPEG 이미지를 한 장씩 보낼 수 있도록 준비한다.
    response = Response(
        video_frames(capture),
        mimetype="multipart/x-mixed-replace; boundary=frame")

    response.call_on_close(capture.release)
    # 준비한 응답을 Flask에 돌려준다.
    return response

"""
사용자가 "/" 홈에 들어간다, 홈은 index.html을 랜더링해 화면에 띄우고 img 태그의 src에 의해
http 요청을 통해 서버에 들어오며 서버는 올바르게 라우트된 핸들러 메서드를 찾아 실행한다
요청은 "/video"로 들어왔고 따라서 함수 video를 실행한다, 함수 video는 영상 파일의 존재 유뮤
경로를 문자열로 변환해 파이썬에서 쓸수 있게 변환하고 영상을 연다 이후 이를 참조하는 변수 capture를
video_frames의 인자로 보낸다. 영상은 VideoCapture를 통해 연다 cv2의 클래스인 VideoCapture는
영상 파일을 열고, 읽는 위치(프레임)를 관리하는 객체를 생성한다..
"""

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

















