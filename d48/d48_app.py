from flask import Flask, render_template

from d48.d48_analyzer import read_records
from d48_analyzer import analyze

app = Flask(__name__)

@app.route('/')
def index():
    return render_template(
        "index.html", title="핫하핫")

@app.route('/about')
def about():
    return render_template(
        "about.html", title="하핫하")

@app.route('/result')
def result():
    data = analyze()
    return render_template(
        "result.html", title="히이하", data=data)

@app.route('/recodes')
def recodes():
    rows = read_records()
    return render_template("recodes.html", title="호이잇", rows=rows)


app.run(debug=True, port=5001)
