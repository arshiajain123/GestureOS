"""Webcam hand-gesture control for the mouse and for zoom.

The preview is mirrored, then MediaPipe Hands labels each hand.
The hand labeled Right moves the pointer and can click, right-click,
scroll, and drag. The hand labeled Left pinches to zoom out and
releases to zoom in. Press q in the camera window to quit.

This module only starts the camera when run as a script.
"""

import math
import time

import cv2
import mediapipe as mp
import numpy as np
import pyautogui

# Camera and model settings. Values match the original controller.
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
WINDOW_TITLE = "AI Gesture Control"

MIN_DETECTION_CONFIDENCE = 0.8
MIN_TRACKING_CONFIDENCE = 0.5
MAX_NUM_HANDS = 2

# Cursor mapping. The fingertip is read inside a margin, then eased
# toward the target by 1/SMOOTHING of the remaining distance each frame.
SMOOTHING = 10
FRAME_MARGIN = 100

# Pixel distances on the camera frame (after converting landmarks to pixels).
CLICK_THRESHOLD = 20
RIGHT_CLICK_THRESHOLD = 20
SCROLL_THRESHOLD = 35
DRAG_THRESHOLD = 20
ZOOM_PINCH_THRESHOLD = 35
SCROLL_SPEED = 15
ZOOM_RELEASE_THRESHOLD = 55

# pyautogui.scroll receives the index fingertip's vertical change divided by this.
SCROLL_SCALE = 5
ZOOM_COOLDOWN_SECONDS = 0.5

# BGR colors for the fingertip markers drawn on the preview.
COLOR_DRAG = (255, 0, 255)
COLOR_SCROLL = (255, 0, 0)
COLOR_RIGHT_CLICK = (0, 0, 255)
COLOR_LEFT_CLICK = (0, 255, 0)
COLOR_POINTER = (0, 255, 255)
COLOR_LEFT_HAND = (0, 0, 255)
MARKER_RADIUS = 10

mp_hands = mp.solutions.hands


def main() -> None:
    """Open the webcam and run gesture control until q is pressed."""
    hands = mp_hands.Hands(
        min_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
        max_num_hands=MAX_NUM_HANDS,
    )

    screen_w, screen_h = pyautogui.size()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

    previous_x, previous_y = 0, 0
    previous_scroll_y = 0
    scroll_mode_active = False
    left_click_locked = False
    right_click_locked = False
    drag_mode_active = False

    last_zoom_time = 0.0
    zoom_locked = False

    while cap.isOpened():
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # Mirror the preview before detection so motion matches a selfie view.
        image = cv2.flip(image, 1)
        image_h, image_w, _ = image.shape
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        results = hands.process(image_rgb)

        left_hand_landmarks = None
        right_hand_landmarks = None

        if results.multi_hand_landmarks and results.multi_handedness:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                handedness_info = results.multi_handedness[i].classification[0]
                if handedness_info.label == "Right":
                    right_hand_landmarks = hand_landmarks
                elif handedness_info.label == "Left":
                    left_hand_landmarks = hand_landmarks

        # Right hand: pointer, clicks, scroll, and drag.
        if right_hand_landmarks:
            index_tip = right_hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            thumb_tip = right_hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
            middle_tip = right_hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
            ring_tip = right_hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_TIP]

            index_x, index_y = int(index_tip.x * image_w), int(index_tip.y * image_h)
            thumb_x, thumb_y = int(thumb_tip.x * image_w), int(thumb_tip.y * image_h)
            middle_x, middle_y = int(middle_tip.x * image_w), int(middle_tip.y * image_h)
            ring_x, ring_y = int(ring_tip.x * image_w), int(ring_tip.y * image_h)

            click_distance = math.hypot(thumb_x - index_x, thumb_y - index_y)
            right_click_distance = math.hypot(thumb_x - middle_x, thumb_y - middle_y)
            scroll_distance = math.hypot(middle_x - index_x, middle_y - index_y)
            drag_distance = math.hypot(thumb_x - ring_x, thumb_y - ring_y)

            # Drag wins over scroll and clicks. The button stays down while
            # the thumb and ring fingertip remain within DRAG_THRESHOLD.
            is_drag_gesture = drag_distance < DRAG_THRESHOLD
            if is_drag_gesture and not drag_mode_active:
                drag_mode_active = True
                pyautogui.mouseDown()
                print("Drag Started")
            elif not is_drag_gesture and drag_mode_active:
                drag_mode_active = False
                pyautogui.mouseUp()
                print("Drag Released")

            if drag_mode_active:
                cv2.circle(image, (thumb_x, thumb_y), MARKER_RADIUS, COLOR_DRAG, cv2.FILLED)
                cv2.circle(image, (ring_x, ring_y), MARKER_RADIUS, COLOR_DRAG, cv2.FILLED)

            if not drag_mode_active:
                if scroll_distance < SCROLL_THRESHOLD:
                    cv2.circle(image, (index_x, index_y), MARKER_RADIUS, COLOR_SCROLL, cv2.FILLED)
                    cv2.circle(image, (middle_x, middle_y), MARKER_RADIUS, COLOR_SCROLL, cv2.FILLED)
                    if not scroll_mode_active:
                        previous_scroll_y = index_y
                        scroll_mode_active = True
                    delta_y = index_y - previous_scroll_y
                    if abs(delta_y) > 2:
                        pyautogui.scroll(int(-delta_y * SCROLL_SPEED))
                        previous_scroll_y = index_y

                elif right_click_distance < RIGHT_CLICK_THRESHOLD and not right_click_locked:
                    cv2.circle(image, (thumb_x, thumb_y), MARKER_RADIUS, COLOR_RIGHT_CLICK, cv2.FILLED)
                    cv2.circle(image, (middle_x, middle_y), MARKER_RADIUS, COLOR_RIGHT_CLICK, cv2.FILLED)
                    pyautogui.rightClick()
                    print("Right Click!")
                    right_click_locked = True

                elif click_distance < CLICK_THRESHOLD and not left_click_locked:
                    cv2.circle(image, (index_x, index_y), MARKER_RADIUS, COLOR_LEFT_CLICK, cv2.FILLED)
                    pyautogui.click()
                    print("Left Click!")
                    left_click_locked = True

                else:
                    # Not scrolling or clicking. Allow a new click once that pinch opens.
                    scroll_mode_active = False
                    if click_distance >= CLICK_THRESHOLD:
                        left_click_locked = False
                    if right_click_distance >= RIGHT_CLICK_THRESHOLD:
                        right_click_locked = False
                    cv2.circle(image, (index_x, index_y), MARKER_RADIUS, COLOR_POINTER, cv2.FILLED)

            # Pointer follows the index fingertip even while clicking, scrolling, or dragging.
            screen_x = np.interp(index_x, (FRAME_MARGIN, image_w - FRAME_MARGIN), (0, screen_w))
            screen_y = np.interp(index_y, (FRAME_MARGIN, image_h - FRAME_MARGIN), (0, screen_h))

            current_x = previous_x + (screen_x - previous_x) / SMOOTHING
            current_y = previous_y + (screen_y - previous_y) / SMOOTHING

            try:
                pyautogui.moveTo(current_x, current_y, duration=0)
            except pyautogui.FailSafeException:
                pass
            previous_x, previous_y = current_x, current_y
        else:
            # Releasing a lost hand also releases a stuck mouse button.
            if drag_mode_active:
                pyautogui.mouseUp()
            scroll_mode_active = False
            left_click_locked = False
            right_click_locked = False
            drag_mode_active = False

                # Left hand: thumb+index zooms out, thumb+middle zooms in. One zoom per pinch.
        if left_hand_landmarks:
            lm = left_hand_landmarks.landmark
            thumb_tip = lm[mp_hands.HandLandmark.THUMB_TIP]
            index_tip = lm[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            middle_tip = lm[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]

            thumb_x, thumb_y = int(thumb_tip.x * image_w), int(thumb_tip.y * image_h)
            index_x, index_y = int(index_tip.x * image_w), int(index_tip.y * image_h)
            middle_x, middle_y = int(middle_tip.x * image_w), int(middle_tip.y * image_h)

            for point in ((thumb_x, thumb_y), (index_x, index_y), (middle_x, middle_y)):
                cv2.circle(image, point, MARKER_RADIUS, COLOR_LEFT_HAND, cv2.FILLED)

            zoom_out_distance = math.hypot(thumb_x - index_x, thumb_y - index_y)
            zoom_in_distance = math.hypot(thumb_x - middle_x, thumb_y - middle_y)
            current_time = time.time()

            if zoom_locked:
                # Wait until the hand opens before allowing the next zoom.
                if zoom_out_distance > ZOOM_RELEASE_THRESHOLD and zoom_in_distance > ZOOM_RELEASE_THRESHOLD:
                    zoom_locked = False
            elif current_time - last_zoom_time > ZOOM_COOLDOWN_SECONDS:
                if zoom_out_distance < ZOOM_PINCH_THRESHOLD:
                    pyautogui.hotkey("ctrl", "-")
                    print("Zoom Out!")
                    zoom_locked = True
                    last_zoom_time = current_time
                elif zoom_in_distance < ZOOM_PINCH_THRESHOLD:
                    pyautogui.hotkey("ctrl", "+")
                    print("Zoom In!")
                    zoom_locked = True
                    last_zoom_time = current_time
        else:
            zoom_locked = False

        cv2.imshow(WINDOW_TITLE, image)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
