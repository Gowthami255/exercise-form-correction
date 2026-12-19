import os
import threading
import time

from flask import Flask, Response, jsonify, render_template, request, send_file, abort
from gtts import gTTS

from engine import WorkoutSession
from phrases import PHRASES, KEYS_BY_EXERCISE

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE, "audio_cache")
os.makedirs(AUDIO_DIR, exist_ok=True)


SOURCE = os.environ.get("VIDEO_SOURCE", "0")
SOURCE = int(SOURCE) if SOURCE.isdigit() else SOURCE

session = None
session_lock = threading.Lock()


def audio_path(key, lang):
    return os.path.join(AUDIO_DIR, f"{key}_{lang}.mp3")


def make_audio(key, lang):
    
    path = audio_path(key, lang)
    if not os.path.exists(path):
        gTTS(text=PHRASES[key][lang], lang=lang).save(path)
    return path


def pregenerate(exercise, lang):
    for key in KEYS_BY_EXERCISE[exercise]:
        try:
            make_audio(key, lang)
        except Exception as e:
            print("gTTS error (check internet):", e)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/start", methods=["POST"])
def start():
    global session
    data = request.get_json(force=True)
    exercise, lang = data.get("exercise"), data.get("language")
    if exercise not in KEYS_BY_EXERCISE or lang not in ("en", "hi", "kn"):
        return jsonify(error="bad exercise or language"), 400
    with session_lock:
        if session:
            session.stop()
            time.sleep(0.3)
        pregenerate(exercise, lang)
        session = WorkoutSession(exercise, lang, SOURCE)
        session.start()
    return jsonify(ok=True)


@app.route("/api/stop", methods=["POST"])
def stop():
    with session_lock:
        if session:
            session.stop()
    return jsonify(ok=True)


@app.route("/api/state")
def state():
    if not session:
        return jsonify(running=False)
    return jsonify(session.snapshot())


@app.route("/video_feed")
def video_feed():
    def gen():
        while True:
            s = session
            if s and s.latest_jpeg:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + s.latest_jpeg + b"\r\n")
            time.sleep(0.03)
    return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/audio/<key>/<lang>.mp3")
def audio(key, lang):
    if key not in PHRASES or lang not in ("en", "hi", "kn"):
        abort(404)
    try:
        return send_file(make_audio(key, lang), mimetype="audio/mpeg")
    except Exception as e:
        print("gTTS error:", e)
        abort(503)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
