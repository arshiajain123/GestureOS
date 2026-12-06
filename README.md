# GestureOS

Control the mouse and page zoom with hand gestures from a webcam.

GestureOS is a desktop prototype: OpenCV reads the camera, MediaPipe Hands
tracks both hands, and PyAutoGUI moves the real pointer. A second, optional
Streamlit page documents those gestures. It does not control the computer.

## Features

- Right-hand pointer with smoothing, left click, right click, scroll, and click-and-drag
- Left-hand pinch to zoom out and release to zoom in, with a short cooldown
- Mirrored camera preview with a colored marker for the gesture in progress
- Press `q` to quit
- A companion reference page (`app.py`) that lists the same gestures as the controller

## Gestures

Distances are in pixels on the camera frame. "Right" and "Left" are MediaPipe's
handedness labels after the frame is mirrored.

| Hand | Gesture | What it does |
| --- | --- | --- |
| Right | Index fingertip | Moves the cursor (smoothed) |
| Right | Thumb and index tips within 20 px | Left click, once per pinch |
| Right | Thumb and middle tips within 20 px | Right click, once per pinch |
| Right | Index and middle tips within 20 px, then move vertically | Scroll |
| Right | Thumb and ring tips within 20 px | Holds the left mouse button (drag) until the pinch opens |
| Left | Thumb and index tips within 40 px | Zoom out (`Ctrl`+`-`) when the pinch closes |
| Left | Open that pinch | Zoom in (`Ctrl`+`+`) when the pinch opens |

On the right hand, only one of drag, scroll, or click runs in a given frame.
Drag is checked first. If there is no drag, scroll is checked before right
click, and right click is checked before left click. The cursor still follows
the index fingertip in every case, including during a drag. The left hand can
zoom while the right hand is on the mouse.

Moving the pinched index and middle fingers **down** in the preview sends a
positive scroll value, which PyAutoGUI treats as scrolling **up**. Moving them
up scrolls down.

## Tech stack

| Piece | Role | Pinned version |
| --- | --- | --- |
| Python | Runtime | 3.10, 3.11, or 3.12 |
| MediaPipe | Hand landmarks (`mp.solutions.hands`) | 0.10.21 |
| OpenCV | Camera, preview, fingertip markers (`opencv-contrib-python`) | 4.11.0.86 |
| NumPy | Map fingertip coordinates onto the screen | 1.26.4 |
| protobuf | Required by this MediaPipe build | 4.25.8 |
| PyAutoGUI | Mouse and zoom hotkeys | 0.9.54 |
| Streamlit | Reference UI only | 1.60.0 |

MediaPipe **0.10.21** is the last release that still includes the legacy
`mp.solutions` API used here (`mp.solutions.hands` and handedness). Starting
with **0.10.30**, that API is gone (`mp.solutions` does not exist). This
project stays on 0.10.21 on purpose.

That release publishes wheels for Python **3.9 through 3.12** and requires
`numpy<2` and `protobuf>=4.25.3,<5`. Streamlit **1.60.0** is the newest
Streamlit 1.x release that still accepts protobuf 4.x, and it requires
Python **3.10+**. Together, the pins in `requirements.txt` support
**Python 3.10, 3.11, and 3.12**. They do not support 3.13 or newer.
Python 3.9 can install MediaPipe 0.10.21, but not the pinned Streamlit.

`opencv-contrib-python` provides `cv2`. Do not also install `opencv-python`;
both packages ship `cv2` and conflict. MediaPipe depends on the contrib package.

## How it works

1. OpenCV opens the default camera and asks for a 640×480 frame. The actual
   frame size is whatever the camera returns.
2. The frame is flipped horizontally, then converted to RGB for MediaPipe.
3. `Hands` runs with `min_detection_confidence=0.8`,
   `min_tracking_confidence=0.5`, and `max_num_hands=2`.
4. Each detected hand is kept by its label (`Right` or `Left`). If two hands
   share a label, the later one in MediaPipe's list is the one that is used.
5. The controller reads four landmarks and turns their normalized `x` and `y`
   (0 to 1) into pixel coordinates with `int(coord * frame_size)`:

   | Landmark | Index |
   | --- | --- |
   | `THUMB_TIP` | 4 |
   | `INDEX_FINGER_TIP` | 8 |
   | `MIDDLE_FINGER_TIP` | 12 |
   | `RING_FINGER_TIP` | 16 |

6. A gesture is a Euclidean distance (`math.hypot`) between two of those
   points, compared with a fixed threshold of 20 pixels (40 for the zoom pinch).

**Pointer smoothing.** The index fingertip is mapped from the inset rectangle
`(100, width - 100)` by `(100, height - 100)` onto the full screen with
`numpy.interp` (values outside the inset are extrapolated). The cursor then
moves a fraction of the remaining gap each frame:

```text
current = previous + (target - previous) / 10
```

`moveTo` is called with `duration=0`. If the pointer hits a screen corner,
PyAutoGUI raises `FailSafeException` and that move is ignored.

**Click debouncing.** A left or right click runs only when its distance is
under 20 pixels and that click is not already locked. The lock clears on a
later frame that is not a drag and not a scroll, once the matching distance
is back to 20 pixels or more. Holding the pinch does not repeat the click.

**Scroll.** On the first frame the index and middle tips are together, the
index fingertip's `y` is stored. Later frames pass
`int((current_y - previous_y) / 5)` to `pyautogui.scroll`.

**Drag.** Crossing under the 20 pixel thumb–ring distance calls `mouseDown()`
once. Crossing back, or losing the right hand, calls `mouseUp()`.

**Zoom cooldown.** A zoom hotkey is sent only when the left-hand pinch opens
or closes at least 0.5 seconds after the previous zoom hotkey. The pinched
flag still updates on cooldown frames, so a transition inside the window is
skipped rather than delayed. Losing the left hand clears the flag and does
not send zoom-in.

## Demo

> **Placeholder.** A GIF is not included yet.
> Record one and commit it as [`docs/demo.gif`](docs/demo.gif).
>
> Show the camera window (`AI Gesture Control`) together with the desktop:
> the cursor following the right index finger, a left click, a right click,
> a scroll, a drag, and a left-hand zoom.
>
> After that file exists, add this line under the heading so the GIF renders:
>
> `![GestureOS demo](docs/demo.gif)`

`docs/PUT_DEMO_GIF_HERE.txt` is only a note. Do not rename it to `demo.gif`.

## Setup

Use Python 3.10, 3.11, or 3.12. On macOS, allow the terminal (or the IDE) to
use the camera, and allow it to control the computer (Accessibility), or the
pointer will not move. On Linux, run this in a normal desktop session.
PyAutoGUI's mouse control is reliable under X11 and unreliable under Wayland.

On Debian or Ubuntu, install Tk before the first run. PyAutoGUI imports
MouseInfo, and that import exits if `tkinter` is missing (`sudo apt install
python3-tk`). If OpenCV then cannot load `libGL.so.1`, install `libgl1` as
well (`sudo apt install libgl1`). Windows and the python.org macOS installer
already include Tk.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

MediaPipe pulls in extra libraries (including JAX). That is expected.

### Run the controller

```bash
python gesture_control.py
```

A window titled **AI Gesture Control** opens. Use the hand MediaPipe calls
Right for the mouse and the hand it calls Left to zoom. Press **q** to quit.
Moving the real mouse into a corner triggers PyAutoGUI's fail-safe and that
particular move is skipped.

### Run the reference UI

```bash
streamlit run app.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`).
The page only explains the gestures. Closing it does not stop the controller,
and the controller does not talk to this page.

## Known limitations

- A webcam and a desktop session are required. With no camera, the script
  opens, finds the capture closed, and exits. There is no recorded demo in
  the repo yet.
- Gesture quality depends on lighting, background, and how much of the hand
  is in frame. Detection confidence is fixed at 0.8. This repository does
  not report accuracy, latency, or frame-rate numbers; they were not measured.
- Handedness comes from MediaPipe on the mirrored frame. A partly visible or
  sideways hand can be labeled Left when it is Right, or the reverse.
- Pinch thresholds are fixed (20 pixels, 40 for zoom) on a frame requested at
  640×480. A different camera resolution changes how large a pinch looks.
- Scroll direction follows image `y`, so it feels inverted relative to the
  finger: down in the preview scrolls up.
- PyAutoGUI waits 0.1 seconds between its own calls by default (`PAUSE`).
  The script does not change that, so scrolls and moves can feel stepped.
- Zoom keystrokes are delivered to the focused application. `Ctrl`+`-` and
  `Ctrl`+`+` zoom a browser; other apps may do something else, or nothing.
- A drag releases the mouse button if the right hand disappears. A left-hand
  pinch that leaves the frame does not send zoom-in.
- A zoom transition during the 0.5 second cooldown is dropped, not repeated later.
- The legacy MediaPipe Solutions API is unmaintained upstream. Newer
  `mediapipe` releases will not run this code without a port.
- The Streamlit app is a static reference. It cannot see hands and cannot
  switch the controller between profiles.

## Future ideas

- Move from `mp.solutions.hands` to the MediaPipe Tasks Hand Landmarker so a
  current MediaPipe release can be used.
- Make the distance thresholds, smoothing, scroll scale, and cooldown
  configurable, and add a way to invert scroll.
- Draw the full hand skeleton on the preview.
- Lower PyAutoGUI's pause for smoother motion, after checking it does not
  flood the input system.
- Add the demo GIF at `docs/demo.gif`.
- If still useful, design volume, mute, and app-switching gestures as new
  behavior. They are not implemented now.

## License

MIT. Copyright 2026 Arshia Jain. See [LICENSE](LICENSE).
