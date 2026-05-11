from flask import Flask, request, jsonify, render_template  # type: ignore[import]
from detector.pipeline import classify

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")

    result = classify(text)

    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True)
