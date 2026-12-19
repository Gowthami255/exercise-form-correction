import cv2
import mediapipe as mp
import numpy as np
import os
import threading
import time
from gtts import gTTS
import pygame

pygame.mixer.init()

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
idxL = mp_pose.PoseLandmark

MIN_SECONDS_BETWEEN_REPS = 1.2
PLANK_FEEDBACK_COOLDOWN = 4.0

SQUAT = {
    "standing_knee": 150,
    "down_knee": 120,
    "min_knee": 60,
    "min_torso": 45
}

PUSHUP = {
    "up_elbow": 145,
    "down_elbow": 120,
    "min_elbow": 55,
    "min_body_line": 155
}

PLANK = {
    "good_body_line": 160,
    "very_bad_body_line": 145
}

FEEDBACK_PHRASES = {
    "good_squat": {
        "en": "Good squat! Keep it up.",
        "hi": "अच्छा स्क्वॉट! ऐसे ही जारी रखें।",
        "kn": "ಒಳ್ಳೆಯ ಸ್ಕ್ವಾಟ್! ಮುಂದುವರಿಸಿ."
    },

    "leaning_forward": {
        "en": "You are leaning too far forward. Keep your back straight.",
        "hi": "आप आगे की ओर बहुत झुक रहे हैं। अपनी पीठ सीधी रखें।",
        "kn": "ನೀವು ತುಂಬಾ ಮುಂದಕ್ಕೆ ಬಾಗಿದ್ದೀರಿ. ನಿಮ್ಮ ಬೆನ್ನನ್ನು ನೇರವಾಗಿ ಇರಿಸಿ."
    },

    "too_deep": {
        "en": "That was too deep. Ease up slightly.",
        "hi": "यह बहुत नीचे था। थोड़ा ऊपर आएं।",
        "kn": "ಅದು ತುಂಬಾ ಆಳವಾಗಿತ್ತು. ಸ್ವಲ್ಪ ಮೇಲೆ ಬನ್ನಿ."
    },

    "good_pushup": {
        "en": "Good push-up! Nice form.",
        "hi": "अच्छा पुश-अप! बढ़िया फॉर्म।",
        "kn": "ಒಳ್ಳೆಯ ಪುಶ್-ಅಪ್! ಚೆನ್ನಾಗಿದೆ."
    },

    "hips_sagging": {
        "en": "Keep your body straight.",
        "hi": "अपने शरीर को सीधा रखें।",
        "kn": "ನಿಮ್ಮ ದೇಹವನ್ನು ನೇರವಾಗಿ ಇಡಿ."
    },

    "shallow_pushup": {
        "en": "Go lower. Bend your elbows more.",
        "hi": "और नीचे जाएं। कोहनी ज्यादा मोड़ें।",
        "kn": "ಇನ್ನೂ ಕೆಳಗೆ ಹೋಗಿ. ಮೊಣಕೈ ಹೆಚ್ಚು ಬಗ್ಗಿಸಿ."
    },

    "plank_good": {
        "en": "Good plank. Keep holding.",
        "hi": "अच्छा प्लैंक। ऐसे ही बने रहें।",
        "kn": "ಒಳ್ಳೆಯ ಪ್ಲ್ಯಾಂಕ್. ಹಾಗೆಯೇ ಮುಂದುವರಿಸಿ."
    },

    "plank_bad": {
        "en": "Keep your body straight.",
        "hi": "अपने शरीर को सीधा रखें।",
        "kn": "ನಿಮ್ಮ ದೇಹವನ್ನು ನೇರವಾಗಿ ಇಡಿ."
    }
}

LANG_CODES = {
    "en": "en",
    "hi": "hi",
    "kn": "kn"
}


def calculate_angle(a, b, c):
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)

    ba = a - b
    bc = c - b

    cosine_angle = np.dot(ba, bc) / (
        np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6
    )

    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    return np.degrees(np.arccos(cosine_angle))


def get_points(landmarks, side, w, h):
    def get_landmark(name):
        return landmarks[idxL[f"{side}_{name}"].value]

    def point(lm):
        return [lm.x * w, lm.y * h]

    return {
        "shoulder": point(get_landmark("SHOULDER")),
        "elbow": point(get_landmark("ELBOW")),
        "wrist": point(get_landmark("WRIST")),
        "hip": point(get_landmark("HIP")),
        "knee": point(get_landmark("KNEE")),
        "ankle": point(get_landmark("ANKLE"))
    }


speech_lock = threading.Lock()
speech_counter = 0


def speak_async(key, language):
    global speech_counter

    def speak():
        global speech_counter

        with speech_lock:
            try:
                text = FEEDBACK_PHRASES[key][language]

                tts = gTTS(
                    text=text,
                    lang=LANG_CODES[language]
                )

                speech_counter += 1

                filename = f"temp_feedback_{speech_counter}.mp3"

                tts.save(filename)

                pygame.mixer.music.load(filename)
                pygame.mixer.music.play()

                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)

                pygame.mixer.music.unload()

                if os.path.exists(filename):
                    os.remove(filename)

            except Exception as e:
                print("Voice feedback error:", e)

    threading.Thread(
        target=speak,
        daemon=True
    ).start()


def choose(prompt, options):
    print(prompt)

    for key, value in options.items():
        print(f"{key} - {value}")

    choice = input(
        f"Enter {'/'.join(options.keys())}: "
    ).strip()

    if choice in options:
        return choice

    return list(options.keys())[0]


def run_squat(pose, cap, language):

    stage = "up"

    rep_count = 0
    correct_reps = 0

    last_rep_time = 0

    rep_error = None
    last_text = ""

    while cap.isOpened():

        ok, frame = cap.read()

        if not ok:
            break

        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = pose.process(rgb)

        note = ""

        if results.pose_landmarks:

            lm = results.pose_landmarks.landmark

            right_visibility = lm[
                idxL.RIGHT_KNEE.value
            ].visibility

            left_visibility = lm[
                idxL.LEFT_KNEE.value
            ].visibility

            side = (
                "RIGHT"
                if right_visibility >= left_visibility
                else "LEFT"
            )

            if max(
                right_visibility,
                left_visibility
            ) >= 0.5:

                p = get_points(
                    lm,
                    side,
                    w,
                    h
                )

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

                dy = (
                    p["hip"][1] -
                    p["shoulder"][1]
                )

                torso_from_vertical = np.degrees(
                    np.arctan2(dx, dy)
                )

                horizontal = (
                    torso_from_vertical > 70
                )

                if horizontal:

                    stage = "up"

                    note = "Not a squat position"

                if (
                    stage == "up"
                    and knee < SQUAT["down_knee"]
                    and not horizontal
                ):

                    stage = "down"
                    rep_error = None

                if stage == "down":

                    if torso < SQUAT["min_torso"]:

                        rep_error = "leaning_forward"

                    elif knee < SQUAT["min_knee"]:

                        rep_error = "too_deep"

                if (
                    stage == "down"
                    and knee > SQUAT["standing_knee"]
                ):

                    stage = "up"

                    now = time.time()

                    if (
                        now - last_rep_time
                        >= MIN_SECONDS_BETWEEN_REPS
                    ):

                        last_rep_time = now

                        rep_count += 1

                        if rep_error is None:

                            correct_reps += 1

                            key = "good_squat"

                        else:

                            key = rep_error

                        last_text = (
                            FEEDBACK_PHRASES[key]["en"]
                        )

                        speak_async(
                            key,
                            language
                        )

                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS
                )

                cv2.putText(
                    frame,
                    f"Knee: {int(knee)} deg",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Torso: {int(torso)} deg",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

        score = (
            int(correct_reps / rep_count * 100)
            if rep_count
            else 0
        )

        cv2.putText(
            frame,
            f"Reps: {rep_count}  Correct: {correct_reps}  Score: {score}%",
            (20, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        if last_text:

            cv2.putText(
                frame,
                last_text,
                (20, 150),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 165, 255),
                2
            )

        if note:

            cv2.putText(
                frame,
                note,
                (20, 190),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        cv2.imshow(
            "Squat Checker - press q to quit",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    print(
        f"\nSquat session: {rep_count} reps, "
        f"{correct_reps} correct"
    )


def run_pushup(pose, cap, language):

    stage = "up"

    rep_count = 0
    correct_reps = 0

    last_rep_time = 0

    rep_error = None
    min_elbow_this_rep = 180

    last_text = ""

    while cap.isOpened():

        ok, frame = cap.read()

        if not ok:
            break

        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = pose.process(rgb)

        if results.pose_landmarks:

            lm = results.pose_landmarks.landmark

            right_visibility = lm[
                idxL.RIGHT_ELBOW.value
            ].visibility

            left_visibility = lm[
                idxL.LEFT_ELBOW.value
            ].visibility

            side = (
                "RIGHT"
                if right_visibility >= left_visibility
                else "LEFT"
            )

            if max(
                right_visibility,
                left_visibility
            ) >= 0.5:

                p = get_points(
                    lm,
                    side,
                    w,
                    h
                )

                elbow = calculate_angle(
                    p["shoulder"],
                    p["elbow"],
                    p["wrist"]
                )

                body_line = calculate_angle(
                    p["shoulder"],
                    p["hip"],
                    p["ankle"]
                )

                if (
                    stage == "up"
                    and elbow <= PUSHUP["down_elbow"]
                ):

                    stage = "down"

                    rep_error = None

                    min_elbow_this_rep = elbow

                if stage == "down":

                    min_elbow_this_rep = min(
                        min_elbow_this_rep,
                        elbow
                    )

                    if (
                        body_line
                        < PUSHUP["min_body_line"]
                    ):

                        rep_error = "hips_sagging"

                if (
                    stage == "down"
                    and elbow >= PUSHUP["up_elbow"]
                ):

                    stage = "up"

                    now = time.time()

                    if (
                        now - last_rep_time
                        >= MIN_SECONDS_BETWEEN_REPS
                    ):

                        last_rep_time = now

                        rep_count += 1

                        if (
                            rep_error is None
                            and min_elbow_this_rep
                            > PUSHUP["down_elbow"]
                        ):

                            rep_error = "shallow_pushup"

                        if rep_error is None:

                            correct_reps += 1

                            key = "good_pushup"

                        else:

                            key = rep_error

                        last_text = (
                            FEEDBACK_PHRASES[key]["en"]
                        )

                        speak_async(
                            key,
                            language
                        )

                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS
                )

                cv2.putText(
                    frame,
                    f"Elbow: {int(elbow)} deg",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Body line: {int(body_line)} deg",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Stage: {stage}",
                    (20, 100),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

        score = (
            int(correct_reps / rep_count * 100)
            if rep_count
            else 0
        )

        cv2.putText(
            frame,
            f"Push-ups: {rep_count}  Correct: {correct_reps}  Score: {score}%",
            (20, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        if last_text:

            cv2.putText(
                frame,
                last_text,
                (20, 180),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 165, 255),
                2
            )

        cv2.imshow(
            "Push-up Checker - press q to quit",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    print(
        f"\nPush-up session: {rep_count} reps, "
        f"{correct_reps} correct"
    )


def run_plank(pose, cap, language):

    start_time = time.time()

    good_frames = 0
    total_frames = 0

    last_feedback_time = 0

    last_text = ""

    while cap.isOpened():

        ok, frame = cap.read()

        if not ok:
            break

        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = pose.process(rgb)

        if results.pose_landmarks:

            lm = results.pose_landmarks.landmark

            right_visibility = lm[
                idxL.RIGHT_HIP.value
            ].visibility

            left_visibility = lm[
                idxL.LEFT_HIP.value
            ].visibility

            side = (
                "RIGHT"
                if right_visibility >= left_visibility
                else "LEFT"
            )

            if max(
                right_visibility,
                left_visibility
            ) >= 0.5:

                p = get_points(
                    lm,
                    side,
                    w,
                    h
                )

                body_line = calculate_angle(
                    p["shoulder"],
                    p["hip"],
                    p["ankle"]
                )

                total_frames += 1

                now = time.time()

                if (
                    body_line
                    >= PLANK["good_body_line"]
                ):

                    key = "plank_good"

                    good_frames += 1

                else:

                    key = "plank_bad"

                if (
                    now - last_feedback_time
                    >= PLANK_FEEDBACK_COOLDOWN
                ):

                    last_feedback_time = now

                    last_text = (
                        FEEDBACK_PHRASES[key]["en"]
                    )

                    speak_async(
                        key,
                        language
                    )

                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS
                )

                cv2.putText(
                    frame,
                    f"Body line: {int(body_line)} deg",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

        hold_time = int(
            time.time() - start_time
        )

        score = (
            int(good_frames / total_frames * 100)
            if total_frames
            else 0
        )

        cv2.putText(
            frame,
            f"Hold: {hold_time}s  Good form: {score}%",
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        if last_text:

            cv2.putText(
                frame,
                last_text,
                (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 165, 255),
                2
            )

        cv2.imshow(
            "Plank Checker - press q to quit",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    score = (
        int(good_frames / total_frames * 100)
        if total_frames
        else 0
    )

    print(
        f"\nPlank session: "
        f"held {int(time.time() - start_time)}s, "
        f"{score}% good form"
    )


def main():

    exercise = choose(
        "Choose exercise:",
        {
            "1": "Squat",
            "2": "Push-up",
            "3": "Plank"
        }
    )

    language_choice = choose(
        "Choose feedback language:",
        {
            "1": "English",
            "2": "Hindi",
            "3": "Kannada"
        }
    )

    language = {
        "1": "en",
        "2": "hi",
        "3": "kn"
    }[language_choice]

    cap = cv2.VideoCapture(0)

    with mp_pose.Pose(
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    ) as pose:

        if exercise == "1":

            run_squat(
                pose,
                cap,
                language
            )

        elif exercise == "2":

            run_pushup(
                pose,
                cap,
                
                language
            )

        else:

            run_plank(
                pose,
                cap,
                language
            )

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()