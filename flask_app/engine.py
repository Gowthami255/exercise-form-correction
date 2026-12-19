# -*- coding: utf-8 -*-
"""
Exercise Form Coach
MediaPipe Pose -> Joint angles -> Exercise form checking
Supports squat, push-up and plank.
"""

import threading
import time

import cv2
import mediapipe as mp
import numpy as np

from phrases import PHRASES


mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
L = mp_pose.PoseLandmark


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

MIN_SECONDS_BETWEEN_REPS = 1.2
PLANK_FEEDBACK_COOLDOWN = 4.0
FEEDBACK_DISPLAY_SECONDS = 3.0

SQUAT = {
    "standing_knee": 140,
    "down_knee": 120,
    "min_knee": 60,
    "min_torso": 45
}

PUSHUP = {
    "up_elbow": 140,
    "down_elbow": 100,
    "start_down_elbow": 110,
    "min_elbow": 55,
    "min_body_line": 155,
    "minimum_duration": 0.25
}

PLANK = {
    "min_body_line": 160,
    "max_body_line": 195
}


# --------------------------------------------------
# ANGLE CALCULATION
# --------------------------------------------------

def calculate_angle(a, b, c):

    a = np.array(a)
    b = np.array(b)
    c = np.array(c)

    ba = a - b
    bc = c - b

    denominator = (
        np.linalg.norm(ba) *
        np.linalg.norm(bc) + 1e-6
    )

    cosine = np.dot(ba, bc) / denominator

    angle = np.degrees(
        np.arccos(np.clip(cosine, -1.0, 1.0))
    )

    return float(angle)


# --------------------------------------------------
# GET BODY LANDMARKS
# --------------------------------------------------

def get_points(lm, side, w, h):

    def get_landmark(name):
        return lm[L[f"{side}_{name.upper()}"].value]

    def point(p):
        return [p.x * w, p.y * h]

    return {
        name: point(get_landmark(name))
        for name in (
            "shoulder",
            "elbow",
            "wrist",
            "hip",
            "knee",
            "ankle"
        )
    }


# --------------------------------------------------
# DISPLAY TEXT
# --------------------------------------------------

def put(frame, text, y, color=(255, 255, 255)):

    cv2.putText(
        frame,
        text,
        (20, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        color,
        2
    )


# --------------------------------------------------
# WORKOUT SESSION
# --------------------------------------------------

class WorkoutSession:

    def __init__(self, exercise, language, source=0):

        self.exercise = exercise
        self.language = language
        self.source = source

        self.lock = threading.Lock()

        self.running = False
        self.latest_jpeg = None

        # Statistics
        self.reps = 0
        self.correct = 0
        self.hold_seconds = 0

        self.good_frames = 0
        self.total_frames = 0

        self.note = ""
        self.angles = {}

        # Voice feedback
        self.feedback_key = None
        self.feedback_time = 0
        self.event_id = 0

        # Exercise state
        self.stage = "waiting"
        self.rep_error = None

        self.min_elbow = 999

        self.last_rep_time = 0
        self.last_plank_fb = 0

        # Squat tracking
        self.squat_down_since = None
        self.squat_min_knee = 180

        # Push-up tracking
        self.pushup_down_since = None
        self.pushup_min_elbow = 180
        self.last_pushup_warning = 0

        self.start_time = time.time()

    # --------------------------------------------------
    # START AND STOP
    # --------------------------------------------------

    def start(self):

        self.running = True

        threading.Thread(
            target=self._loop,
            daemon=True
        ).start()

    def stop(self):

        self.running = False

    # --------------------------------------------------
    # SEND DATA TO FLASK
    # --------------------------------------------------

    def snapshot(self):

        with self.lock:

            if self.exercise == "plank":

                score = (
                    int(self.good_frames / self.total_frames * 100)
                    if self.total_frames else 0
                )

            else:

                score = (
                    int(self.correct / self.reps * 100)
                    if self.reps else 0
                )

            key = self.feedback_key

            if time.time() - self.feedback_time > FEEDBACK_DISPLAY_SECONDS:
                key = None

            return {
                "running": self.running,
                "exercise": self.exercise,
                "language": self.language,

                "reps": self.reps,
                "correct": self.correct,
                "score": score,

                "hold_seconds": self.hold_seconds,

                "angles": self.angles,
                "note": self.note,

                "event_id": self.event_id,

                "feedback_key": key,

                "feedback_text": (
                    PHRASES[key][self.language]
                    if key else ""
                ),

                "good": (
                    bool(key) and
                    key in (
                        "good_squat",
                        "good_pushup",
                        "plank_good"
                    )
                )
            }

    # --------------------------------------------------
    # VOICE FEEDBACK EVENT
    # --------------------------------------------------

    def _event(self, key):

        self.feedback_key = key
        self.feedback_time = time.time()
        self.event_id += 1

    # --------------------------------------------------
    # VIDEO PROCESSING LOOP
    # --------------------------------------------------

    def _loop(self):

        cap = cv2.VideoCapture(self.source)

        self.start_time = time.time()

        with mp_pose.Pose(
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        ) as pose:

            while self.running and cap.isOpened():

                ok, frame = cap.read()

                if not ok:
                    break

                h, w = frame.shape[:2]

                rgb = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                res = pose.process(rgb)

                with self.lock:

                    if res.pose_landmarks:

                        getattr(
                            self,
                            "_" + self.exercise
                        )(
                            res.pose_landmarks.landmark,
                            frame,
                            w,
                            h
                        )

                        mp_drawing.draw_landmarks(
                            frame,
                            res.pose_landmarks,
                            mp_pose.POSE_CONNECTIONS
                        )

                    else:

                        self.note = "Person not detected"

                    if self.exercise == "plank":
                        self.hold_seconds = int(
                            time.time() - self.start_time
                        )

                ok2, buf = cv2.imencode(
                    ".jpg",
                    frame,
                    [cv2.IMWRITE_JPEG_QUALITY, 80]
                )

                if ok2:
                    self.latest_jpeg = buf.tobytes()

                time.sleep(0.01)

        cap.release()

        self.running = False

    # --------------------------------------------------
    # SELECT VISIBLE BODY SIDE
    # --------------------------------------------------

    def _side(self, lm, joint):

        right = lm[L[f"RIGHT_{joint}"].value].visibility
        left = lm[L[f"LEFT_{joint}"].value].visibility

        if right >= left:
            return "RIGHT", right

        return "LEFT", left

    # --------------------------------------------------
    # CHECK PUSH-UP / PLANK BODY POSITION
    # --------------------------------------------------

    def _ready_for_floor_exercise(self, lm, side, w, h):

        for joint in (
            "SHOULDER",
            "ELBOW",
            "WRIST",
            "HIP",
            "ANKLE"
        ):

            if lm[L[f"{side}_{joint}"].value].visibility < 0.5:

                self.note = (
                    "Show your full body side-on "
                    "(head to feet)"
                )

                return None

        p = get_points(lm, side, w, h)

        dx = abs(
            p["shoulder"][0] -
            p["ankle"][0]
        )

        dy = abs(
            p["shoulder"][1] -
            p["ankle"][1]
        )

        # The body should be approximately horizontal.
        if dx < dy * 1.2:

            self.note = (
                "Get into push-up / plank position "
                "(body horizontal)"
            )

            self.stage = "waiting"
            self.pushup_down_since = None

            return None

        self.note = ""

        return p

    # --------------------------------------------------
    # SQUAT DETECTION
    # --------------------------------------------------

    def _squat(self, lm, frame, w, h):

        side, visibility = self._side(lm, "KNEE")

        if visibility < 0.6:

            self.note = "Make your full body visible"
            return

        for joint in (
            "SHOULDER",
            "HIP",
            "KNEE",
            "ANKLE"
        ):

            if lm[L[f"{side}_{joint}"].value].visibility < 0.6:

                self.note = "Keep your full body visible"
                return

        p = get_points(lm, side, w, h)

        knee = calculate_angle(
            p["hip"],
            p["knee"],
            p["ankle"]
        )

        torso = calculate_angle(
            p["shoulder"],
            p["hip"],
            p["knee"]
        )

        dx = abs(
            p["shoulder"][0] -
            p["hip"][0]
        )

        dy = p["hip"][1] - p["shoulder"][1]

        horizontal = (
            np.degrees(np.arctan2(dx, dy)) > 70
        )

        self.angles = {
            "Knee": int(knee),
            "Torso": int(torso)
        }

        put(frame, f"Knee: {int(knee)} deg", 40)
        put(frame, f"Torso: {int(torso)} deg", 70)

        if horizontal:

            self.stage = "waiting"
            self.squat_down_since = None

            self.note = "Stand upright for squats"

            return

        # Wait for standing position
        if self.stage == "waiting":

            if knee >= SQUAT["standing_knee"]:

                self.stage = "up"

                self.note = "Ready - Start your squat"

            else:

                self.note = "Stand upright to begin"

            return

        # Detect downward movement
        if self.stage == "up":

            if knee <= SQUAT["down_knee"]:

                self.stage = "down"

                self.squat_down_since = time.time()

                self.squat_min_knee = knee

                self.rep_error = None

                self.note = "Good - Now stand up"

            else:

                self.note = "Waiting for squat movement"

            return

        # Track squat position
        if self.stage == "down":

            self.squat_min_knee = min(
                self.squat_min_knee,
                knee
            )

            if torso < SQUAT["min_torso"]:

                self.rep_error = "leaning_forward"

            if knee < SQUAT["min_knee"]:

                self.rep_error = "too_deep"

            self.note = "Push up and return to standing"

            # Detect return to standing
            if knee >= SQUAT["standing_knee"]:

                duration = (
                    time.time() -
                    self.squat_down_since
                )

                self.stage = "up"

                if duration >= 0.25:

                    now = time.time()

                    if (
                        now - self.last_rep_time
                        >= MIN_SECONDS_BETWEEN_REPS
                    ):

                        self.last_rep_time = now

                        self.reps += 1

                        if self.rep_error is None:
                            self.correct += 1

                        if self.rep_error is None:
                            self._event("good_squat")
                        else:
                            self._event(self.rep_error)

                self.squat_down_since = None

                self.note = "Ready for next squat"

    # --------------------------------------------------
    # PUSH-UP DETECTION - CORRECTED
    # --------------------------------------------------

    def _pushup(self, lm, frame, w, h):

        side, visibility = self._side(lm, "ELBOW")

        if visibility < 0.5:
            self.note = "Keep your arms visible"
            return

        p = self._ready_for_floor_exercise(
            lm, side, w, h
        )

        if p is None:
            return

        elbow = calculate_angle(
            p["shoulder"],
            p["elbow"],
            p["wrist"]
        )

        body = calculate_angle(
            p["shoulder"],
            p["hip"],
            p["ankle"]
        )

        self.angles = {
            "Elbow": int(elbow),
            "Body line": int(body)
        }

        put(frame, f"Elbow: {int(elbow)} deg", 40)
        put(frame, f"Body line: {int(body)} deg", 70)

        now = time.time()

        # Check body alignment
        body_good = body >= PUSHUP["min_body_line"]

        # Give correction when body alignment is wrong
        if not body_good:

            self.note = "Keep your body straight"

            if now - self.last_pushup_warning >= 3.0:
                self._event("body_alignment")
                self.last_pushup_warning = now

            if self.stage == "down":
                self.rep_error = "hips_sagging"

        # STEP 1: Wait for correct starting position
        if self.stage == "waiting":

            if elbow >= PUSHUP["up_elbow"]:

                if body_good:
                    self.stage = "up"
                    self.note = "Ready - Bend your elbows"
                else:
                    self.note = "Keep your body straight"

            else:
                self.note = "Start with arms extended"

            return

        # STEP 2: Detect downward movement
        if self.stage == "up":

            if not body_good:
                return

            if elbow <= PUSHUP["start_down_elbow"]:

                self.stage = "down"
                self.pushup_down_since = now
                self.pushup_min_elbow = elbow
                self.rep_error = None

                self.note = "Good - Now push back up"

            else:
                self.note = "Bend your elbows to go down"

            return

        # STEP 3: Track downward position
        if self.stage == "down":

            self.pushup_min_elbow = min(
                self.pushup_min_elbow,
                elbow
            )

            if not body_good:
                self.rep_error = "hips_sagging"

            self.note = "Push up and fully extend your arms"

            # STEP 4: Detect return to top position
            if elbow >= PUSHUP["up_elbow"]:

                duration = (
                    now - self.pushup_down_since
                    if self.pushup_down_since else 0
                )

                self.stage = "up"

                if duration >= PUSHUP["minimum_duration"]:

                    if now - self.last_rep_time >= MIN_SECONDS_BETWEEN_REPS:

                        if self.pushup_min_elbow > PUSHUP["down_elbow"]:
                            self.rep_error = "shallow_pushup"

                        self.last_rep_time = now
                        self.reps += 1

                        if self.rep_error is None:
                            self.correct += 1
                            self._event("good_pushup")
                        else:
                            self._event(self.rep_error)

                self.pushup_down_since = None
                self.note = "Ready for next push-up"
    # --------------------------------------------------
    # PLANK DETECTION
    # --------------------------------------------------

    def _plank(self, lm, frame, w, h):

        side, visibility = self._side(lm, "HIP")

        if visibility < 0.5:
            return

        p = self._ready_for_floor_exercise(
            lm, side, w, h
        )

        if p is None:
            return

        body = calculate_angle(
            p["shoulder"],
            p["hip"],
            p["ankle"]
        )

        self.total_frames += 1

        if body < PLANK["min_body_line"] - 15:

            key = "plank_hips_low"

        elif body < PLANK["min_body_line"]:

            key = "plank_hips_high"

        else:

            key = "plank_good"

            self.good_frames += 1

        now = time.time()

        if (
            now - self.last_plank_fb
            >= PLANK_FEEDBACK_COOLDOWN
        ):

            self.last_plank_fb = now

            self._event(key)

        self.angles = {
            "Body line": int(body)
        }

        put(
            frame,
            f"Body line: {int(body)} deg",
            40
        )