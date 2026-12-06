"""Companion reference for GestureOS.

Documents the gestures implemented in gesture_control.py.
This page does not open a camera and does not move the mouse.
"""

import streamlit as st

st.set_page_config(
    page_title="GestureOS",
    page_icon="🖐️",
    layout="centered",
)

st.title("GestureOS")
st.write(
    "A webcam controller that moves the pointer, clicks, scrolls, drags, "
    "and zooms from hand landmarks. This page is a reference for those "
    "gestures. It does not listen to a camera or send input."
)
st.caption(
    "Live control is `gesture_control.py`. Both hands are active at once; "
    "there are no separate modes. Press **q** in the camera window to quit."
)

group = st.radio(
    "Browse a gesture group",
    ("Pointer", "Clicks", "Scroll", "Drag", "Zoom"),
    horizontal=True,
)

st.divider()

# Static labels for the selected group. Not a detector.
EXAMPLES = {
    "Pointer": (
        "Right hand, index fingertip",
        "Cursor eases toward that fingertip",
    ),
    "Clicks": (
        "Right hand pinches",
        "Thumb–index: left click. Thumb–middle: right click.",
    ),
    "Scroll": (
        "Right hand, index and middle tips together",
        "Vertical movement of the index fingertip scrolls",
    ),
    "Drag": (
        "Right hand, thumb and ring tips together",
        "Mouse button held down until the pinch opens",
    ),
    "Zoom": (
        "Left hand, thumb and index",
        "Pinch sends Ctrl+minus. Release sends Ctrl+plus.",
    ),
}

DETAILS = {
    "Pointer": """
The hand MediaPipe labels **Right** drives the pointer.

- The **index fingertip** is mapped from the camera frame onto the full screen.
- A **100 pixel** margin around the frame is the active area, so the cursor can reach the screen edges without the finger leaving the image.
- Each frame the cursor moves **one tenth** of the remaining distance toward that point.
- The pointer keeps moving during a click, a scroll, and a drag.
""",
    "Clicks": """
Pinch distances are measured in **pixels** on the camera frame. A click fires once, then waits until that pinch opens.

- **Thumb tip and index tip closer than 20 pixels:** left click.
- **Thumb tip and middle tip closer than 20 pixels:** right click.
- Right click is checked **before** left click.
- Neither click is checked while a drag pinch is held, or while the index and middle tips are together (that frame is a scroll).
""",
    "Scroll": """
**Index tip and middle tip closer than 20 pixels** on the right hand starts a scroll.

- The script sends `pyautogui.scroll` with the change in the index fingertip's **image y**, divided by **5** (`int(delta_y / 5)`).
- Image y grows downward. A positive value scrolls **up** in PyAutoGUI, so moving the pinched fingers down in the preview scrolls up, and moving them up scrolls down.
- Scroll is ignored while a thumb–ring drag is active. It takes priority over both clicks.
""",
    "Drag": """
**Thumb tip and ring tip closer than 20 pixels** on the right hand is a drag.

- The first frame of that pinch calls `mouseDown()` (left button).
- Opening the pinch, or losing the right hand, calls `mouseUp()`.
- While the button is down, scroll and clicks are not evaluated. The index fingertip still moves the cursor, so you can drag.
""",
    "Zoom": """
The hand MediaPipe labels **Left** only zooms. It does not move the cursor.

- **Thumb tip and index tip closer than 40 pixels:** `Ctrl`+`-` (zoom out) on the frame the pinch closes.
- **Opening that pinch:** `Ctrl`+`+` (zoom in).
- At least **0.5 seconds** must pass between zoom keystrokes. A pinch or release that happens during the cooldown is not queued.
- If the left hand leaves the frame, the pinch state resets and **no** zoom-in key is sent.
- Keys go to whichever application is focused. Browsers usually treat them as zoom.
""",
}

gesture_name, action_name = EXAMPLES[group]

col1, col2 = st.columns(2)
with col1:
    st.subheader("Gesture")
    st.info(gesture_name, icon="🖐️")
with col2:
    st.subheader("What the live app does")
    st.info(action_name, icon="🖱️")

st.caption("These two cards are a written example for the group you selected. Nothing is being detected.")

st.subheader("Available gestures in this group")
st.markdown(DETAILS[group])

st.divider()
st.subheader("Priority on the right hand")
st.markdown(
    """
1. **Thumb–ring** pinch holds a drag.
2. Otherwise, **index–middle** together scrolls.
3. Otherwise, **thumb–middle** right-clicks once per pinch.
4. Otherwise, **thumb–index** left-clicks once per pinch.
5. The **index fingertip** moves the cursor whenever the right hand is visible.

The left-hand zoom pinch is independent and can happen at the same time.
"""
)

st.subheader("Not in this project")
st.markdown(
    """
An earlier sketch of this page described thumbs-up and thumbs-down scrolling,
swipes that switch apps, a peace sign for mute, and a palm or fist for volume.
**The controller does not do those.** The list above is the behavior in
`gesture_control.py`.
"""
)

st.subheader("Run the controller")
st.code("python gesture_control.py", language="bash")
st.caption("Setup, the full gesture table, and limitations are in the README.")
