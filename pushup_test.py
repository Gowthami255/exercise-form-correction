import cv2
import mediapipe as mp
import numpy as np

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils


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


cap = cv2.VideoCapture(0)

stage = "up"
reps = 0

with mp_pose.Pose(
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
) as pose:

    while cap.isOpened():

        success, frame = cap.read()

        if not success:
            break

        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = pose.process(rgb)

        if results.pose_landmarks:

            landmarks = results.pose_landmarks.landmark
            idx = mp_pose.PoseLandmark

            shoulder = landmarks[
                idx.RIGHT_SHOULDER.value
            ]

            elbow = landmarks[
                idx.RIGHT_ELBOW.value
            ]

            wrist = landmarks[
                idx.RIGHT_WRIST.value
            ]

            shoulder_point = [
                shoulder.x * w,
                shoulder.y * h
            ]

            elbow_point = [
                elbow.x * w,
                elbow.y * h
            ]

            wrist_point = [
                wrist.x * w,
                wrist.y * h
            ]

            elbow_angle = calculate_angle(
                shoulder_point,
                elbow_point,
                wrist_point
            )

            if elbow_angle > 150:
                stage = "up"

            if elbow_angle < 90 and stage == "up":
                stage = "down"

            if elbow_angle > 150 and stage == "down":
                reps += 1
                stage = "up"

            mp_drawing.draw_landmarks(
                frame,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS
            )

            cv2.putText(
                frame,
                f"Elbow: {int(elbow_angle)} deg",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"Stage: {stage}",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"Push-ups: {reps}",
                (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

        cv2.imshow(
            "Push-up Test",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()