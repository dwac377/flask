import ipaddress
import time
from pathlib import Path
from pydoc import text
from urllib import response
from xxlimited_35 import error

import cv2
from flask import Flask, Response, render_template, abort, jsonify, request

app = Flask(__name__)
# VIDEO_PATH = Path(__file__).parent / 'assets' / 'video.mp4'

STREAM_URL = "http://{address}"
cameras = {}

"""
IP주소는 이제 사용자가 홈페이지에서 직접 입력하며
카메라의 이름과 IP 주소를 입력해 여러 카메라를 등록할 수 있다
"""

# 카메라의 이름 유효성 검사
def check_name(name):
    return 1 <= len(name) <= 20 and name.isalnum()
# IP 주소 유효성 검사 -> bool은 반환 값을 명시해주는 파이썬 문법 안써도 된다.
def check_address(text) -> bool:
    text = text.partition("/")[0]
    host, colon, port = text.partition(":")
    try:
        id = ipaddress.IPv4Address(host)
    except ValueError:
        return False
    if not id.is_private:
        return False
    return port == "" or (port.isdigit() and int(port) <= 65535)

# 비디오를 매 프레임 단위로 이미지로 인코딩
def video_frames(capture):
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        encoded, buffer = cv2.imencode('.jpg', frame)
        if not encoded:
            break

        jpeg = buffer.tobytes()
        length = f"Content-Length: {len(jpeg)}\r\n".encode("ascii")

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n"
            + length
            + b"\r\n"
            + jpeg
            + b"\r\n"
        )

    yield (b'--frame\r\n')
@app.route("/")
def home() -> str:
    return render_template("pick.html")

# HTML에선 CRUD를 GET, POST, patch, DEL라고 한다 즉 READ = GET이다
@app.route("/api/cameras", methods=["GET"])
def list_cameras() -> Response:
    return jsonify(sorted(cameras))

# 카메라 추가, Create = POST 새로운 카메라를 등록한다
@app.route("/api/cameras", methods=["POST"])
# 반환 값 명시 -> tuple로 반환
def add_cameras() -> tuple:
    # POST로 받아온 JSON 본문을 DATA에 참조시킨다 silent=True는 오류(잘못된 양식)가 발생하면 NULL처리한다
    data = request.get_json(silent=True)
    # isinstance 데이터가 특정 타입이 맞는지 확인한다 즉 data의 타입이 dict가 아니라면 비운다
    if not isinstance(data, dict):
        data = {}
    # 이름과 주소를 가져와 문자열로 변환하고 strip()은 문자열의 접두와 접미의 공백을 지운다.
    name = str(data.get("name", "")).strip()
    address = str(data.get("address", "")).strip()
    # 주소의 접두, 접미의 /를 제거한다
    address = address.removeprefix("https://").strip("/")
    # 이름, 주소 유효성 검사
    if not check_name(name):
        return jsonify(error="이름은 글자와 숫자만 1~20자 내에")
    if not check_address(address):
        return jsonify(error="사설 ip만")
    # 입력된 카메라와 주소를 json으로 반환한다 key=이름 value=주소
    cameras[name] = address
    return jsonify(name=name), 200

# CRUD의 D = HTTP 메서드 DELETE 즉 데이터 삭제
@app.route("/api/cameras/<name>", methods=["DELETE"])
# 반환 값 명시 -> 튜플
def delete_cameras(name) -> tuple:
    # 유효성 검사 삭제하려는 카메라 이름이 틀릴 시
    if name not in cameras:
        return jsonify(error="미등록된 카메라")
    # 삭제
    del cameras[name]
    return jsonify(name=name), 200

@app.route("/video/<name>")
def video(name):

    if name not in cameras:
        return "등록되지 않은 카메라입니다", 404

    address = cameras[name]
    if "/" in address:
        url = "http://" + address
    else:
        url = STREAM_URL.format(address=address)
    capture = cv2.VideoCapture(url)
    if not capture.isOpened():
        return jsonify(error="카메라를 열지 못했"), 502

    response = Response(
        video_frames(capture),
        mimetype="multipart/x-mixed-replace; boundary=frame")

    return response

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

















