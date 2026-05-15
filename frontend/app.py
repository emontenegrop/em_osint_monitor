import os
from flask import Flask, render_template, jsonify
import requests
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
PUBLIC_BACKEND_URL = os.getenv("PUBLIC_BACKEND_URL", BACKEND_URL)


@app.route("/")
def index():
    return render_template("index.html", backend_url=PUBLIC_BACKEND_URL)


@app.route("/health")
def health():
    try:
        resp = requests.get(f"{BACKEND_URL}/api/health", timeout=5)
        backend_status = resp.json()
    except Exception as e:
        backend_status = {"status": "unreachable", "error": str(e)}
    return jsonify({"frontend": "ok", "backend": backend_status})


if __name__ == "__main__":
    port = int(os.getenv("FRONTEND_PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
