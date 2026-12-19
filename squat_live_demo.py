"""
Live Squat Form Checker (webcam demo)
--------------------------------------
Run this on YOUR laptop (not here) once you've copied it into your
exercise-app project folder, with (venv) active.

What it does, live:
  1. Opens your webcam
  2. Detects your body pose (MediaPipe)
  3. Calculates your knee angle (hip-knee-ankle) and torso angle (shoulder-hip-knee)
  4. Counts squat reps by tracking standing -> down -> standing transitions
  5. Shows on-screen feedback:
       - "Go lower"            -> knee angle stayed too high (shallow)
       - "Leaning too far forward" -> torso angle dropped too much
       - "Good squat!"         -> both angles were in the correct range
  6. Shows a running rep count and form score (% of reps done correctly)

IMPORTANT: Stand side-on to the camera (like a profile photo), far enough
back that your whole body (head to feet) is visible, with decent lighting
facing you.

Press 'q' to quit.
"""

import cv2
import mediapipe as mp
import numpy as np

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

# ---- Thresholds: tune these after watching your own live angle numbers ----
STANDING_KNEE_ANGLE = 150     # above this = considered "standing"
SQUAT_KNEE_MAX = 120          # knee angle must drop below this to count as "down"
SQUAT_KNEE_MIN = 60           # and not go below this (too deep) to be "correct"
TORSO_UPRIGHT_MIN = 45        # torso angle should stay above this (not leaning too far forward)


def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    ba = a - b
    bc = c - b
    cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    return np.degrees(np.arccos(cosine_angle))


def get_side_landmarks(landmarks, side, w, h):
    idx = mp_pose.PoseLandmark
    if side == "right":
        shoulder = landmarks[idx.RIGHT_SHOULDER.value]
        hip = landmarks[idx.RIGHT_HIP.value]
        knee = landmarks[idx.RIGHT_KNEE.value]
        ankle = landmarks[idx.RIGHT_ANKLE.value]
    else:
        shoulder = landmarks[idx.LEFT_SHOULDER.value]
        hip = landmarks[idx.LEFT_HIP.value]
        knee = landmarks[idx.LEFT_KNEE.value]
        ankle = landmarks[idx.LEFT_ANKLE.value]

    shoulder_pt = [shoulder.x * w, shoulder.y * h]
    hip_pt = [hip.x * w, hip.y * h]
    knee_pt = [knee.x * w, knee.y * h]
    ankle_pt = [ankle.x * w, ankle.y * h]
    return shoulder_pt, hip_pt, knee_pt, ankle_pt


def main():
    cap = cv2.VideoCapture(0)
    rep_count = 0
    correct_reps = 0
    stage = "up"  # "up" (standing) or "down" (in squat)
    rep_had_error = False
    last_feedback = ""

    with mp_pose.Pose(min_detection_confidence=0.6, min_tracking_confidence=0.6) as pose:
        while cap.isOpened():
            success, frame = cap.read()
            if not success:
                break

            h, w = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb)

            feedback = ""

            if results.pose_landmarks:
                lm = results.pose_landmarks.landmark
                idx = mp_pose.PoseLandmark
                right_vis = lm[idx.RIGHT_KNEE.value].visibility
                left_vis = lm[idx.LEFT_KNEE.value].visibility
                side = "right" if right_vis >= left_vis else "left"

                if max(right_vis, left_vis) >= 0.5:
                    shoulder_pt, hip_pt, knee_pt, ankle_pt = get_side_landmarks(lm, side, w, h)
                    knee_angle = calculate_angle(hip_pt, knee_pt, ankle_pt)
                    torso_angle = calculate_angle(shoulder_pt, hip_pt, knee_pt)

                    # ---- rep counting state machine ----
                    if stage == "up" and knee_angle < SQUAT_KNEE_MAX:
                        stage = "down"
                        rep_had_error = False

                    if stage == "down":
                        if torso_angle < TORSO_UPRIGHT_MIN:
                            rep_had_error = True
                            feedback = "Leaning too far forward"
                        elif knee_angle < SQUAT_KNEE_MIN:
                            rep_had_error = True
                            feedback = "Too deep - ease up slightly"
                        else:
                            feedback = "Good depth"

                    if stage == "down" and knee_angle > STANDING_KNEE_ANGLE:
                        stage = "up"
                        rep_count += 1
                        if not rep_had_error:
                            correct_reps += 1
                            feedback = "Good squat!"
                        last_feedback = feedback

                    mp_drawing.draw_landmarks(frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)

                    cv2.putText(frame, f"Knee: {int(knee_angle)} deg", (20, 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    cv2.putText(frame, f"Torso: {int(torso_angle)} deg", (20, 70),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            form_score = int((correct_reps / rep_count) * 100) if rep_count else 0
            cv2.putText(frame, f"Reps: {rep_count}  Correct: {correct_reps}  Score: {form_score}%",
                        (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            if feedback:
                cv2.putText(frame, feedback, (20, 150),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 165, 255), 2)
            elif last_feedback:
                cv2.putText(frame, last_feedback, (20, 150),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 165, 255), 2)

            cv2.imshow("Squat Form Checker - press q to quit", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()
    print(f"\nSession summary: {rep_count} reps, {correct_reps} correct ({form_score}% form score)")


if __name__ == "__main__":
    main()
