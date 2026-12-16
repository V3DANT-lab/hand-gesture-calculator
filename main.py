"""Real-time hand-gesture calculator.

Run with::

    python main.py

The app captures the webcam feed, detects a hand with MediaPipe Hands, and
counts raised fingers.  Two operands are captured sequentially (SPACE to
confirm), then the screen displays all four arithmetic operations on those
operands, rendered with an antialiased Pillow TrueType font.

Controls
--------
* ``SPACE`` -- confirm the current finger count as the operand for this stage.
* ``R``     -- reset to the first stage and clear captured operands.
* ``Q`` / ``ESC`` -- quit the app.
"""

from __future__ import annotations

import os
import sys
from enum import Enum, auto
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

# Local imports -- the project root is on sys.path because main.py lives there.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.calculator import all_operations
from utils.finger_counter import count_fingers, count_fingers_with_details
from utils.text_renderer import COLOR_BAD, COLOR_GOOD, COLOR_OK, draw_text_pil, find_font_path
from utils.voice import speak_async

# ---------------------------------------------------------------------------
# Configuration -- tweak these constants to change app behaviour.
# ---------------------------------------------------------------------------
WEBCAM_INDEX = 0                          # 0 = default camera; try 1 if 0 fails.
MAX_NUM_HANDS = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.6
FONT_SIZE = 44
FONT_PATH: Optional[str] = find_font_path()

# Top-left status text size (also rendered with Pillow for antialiasing).
STATUS_FONT_SIZE = 28
HELPER_TEXT = "SPACE = confirm   |   R = reset   |   Q = quit"

# Stage labels shown to the user.
STAGE_LABELS = {
    "STAGE_CAPTURE_FIRST": "Stage 1/3 - Show first operand",
    "STAGE_CAPTURE_SECOND": "Stage 2/3 - Show second operand",
    "STAGE_RESULTS": "Stage 3/3 - Results",
}


class Stage(Enum):
    """State-machine stages for the capture / compute flow."""

    CAPTURE_FIRST = auto()
    CAPTURE_SECOND = auto()
    RESULTS = auto()


def _format_results_lines(first: int, second: int) -> List[Tuple[str, Tuple[int, int, int, int]]]:
    """Build the ``(text, colour)`` tuples for the results panel.

    Operations with divisor of zero render in red; other lines in soft green.
    """
    results = all_operations(first, second)
    op_glyph = {
        "+": "+",
        "-": "-",
        "*": "\u00d7",
        "/": "\u00f7",
        "%": "%",
        "//": "\u22f5",  # floor division symbol
        "**": "^",  # exponentiation
    }
    lines: List[Tuple[str, Tuple[int, int, int, int]]] = []
    for op in ("+", "-", "*", "/", "%", "//", "**"):
        glyph = op_glyph[op]
        value = results[op]
        if op in ("/", "%", "//") and value == "undefined":
            text = f"{first} {glyph} {second} = undefined"
            lines.append((text, COLOR_BAD))
        else:
            text = f"{first} {glyph} {second} = {value}"
            lines.append((text, COLOR_GOOD if op in ("/", "%", "//") else COLOR_OK))
    return lines


def _draw_status_panel(
    frame: np.ndarray,
    stage: Stage,
    fingers: int,
    first: Optional[int],
    second: Optional[int],
    no_hand: bool,
    font_path: Optional[str],
) -> np.ndarray:
    """Overlay the top-left status block (stage + operands + helper line)."""
    stage_label = STAGE_LABELS.get(stage.name, stage.name)

    pieces: List[Tuple[str, Tuple[int, int, int, int]]] = [
        (stage_label, COLOR_OK),
    ]
    if no_hand:
        pieces.append((f"Fingers detected: none (last: {fingers})", COLOR_BAD))
    else:
        pieces.append((f"Fingers detected: {fingers}", COLOR_GOOD))

    operand_parts: List[str] = []
    if first is not None:
        operand_parts.append(f"First: {first}")
    if second is not None:
        operand_parts.append(f"Second: {second}")
    if operand_parts:
        pieces.append(("   |   ".join(operand_parts), COLOR_OK))

    pieces.append((HELPER_TEXT, COLOR_OK))

    # Render the status block top-left using the same Pillow renderer, but at a
    # smaller size.  Position is forced to "top" so it does not cover the
    # results panel.
    return draw_text_pil(
        frame,
        pieces,
        font_path=font_path,
        size=STATUS_FONT_SIZE,
        position="top",
        padding=14,
        line_gap=6,
    )


def _draw_results_panel(
    frame: np.ndarray,
    first: int,
    second: int,
    font_path: Optional[str],
) -> np.ndarray:
    """Overlay the four arithmetic equations, centered on the frame."""
    return draw_text_pil(
        frame,
        _format_results_lines(first, second),
        font_path=font_path,
        size=FONT_SIZE,
        position="results",
        padding=28,
        line_gap=14,
    )


def run() -> None:
    """Open the webcam, run the gesture-capture state machine, and exit cleanly.

    This function never returns normally: it exits when the user presses ``Q``
    or ``ESC``, or when the webcam cannot be opened.
    """
    cap = cv2.VideoCapture(WEBCAM_INDEX)
    if not cap.isOpened():
        print(
            f"[ERROR] Could not open webcam index {WEBCAM_INDEX}. "
            "Tip: change WEBCAM_INDEX in main.py to 1 (or 2) and retry.",
            file=sys.stderr,
        )
        return

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=MAX_NUM_HANDS,
        min_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
    )

    stage: Stage = Stage.CAPTURE_FIRST
    first_num: Optional[int] = None
    second_num: Optional[int] = None
    last_finger_count: int = 0   # remembered to avoid flicker when no hand is detected.

    try:
        print("Hand-gesture calculator is running. Press Q or ESC to quit.")
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[WARN] Empty frame read from webcam; retrying...", file=sys.stderr)
                continue

            # Mirror horizontally so it feels natural to the user.
            frame = cv2.flip(frame, 1)

            # MediaPipe expects RGB.
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            no_hand = True
            if results.multi_hand_landmarks:
                no_hand = False
                # Only consider the first hand (max_num_hands == 1).
                hand_lms = results.multi_hand_landmarks[0]
                handedness = None
                if results.multi_handedness:
                    first = results.multi_handedness[0]
                    try:
                        handedness = first.classification[0].label
                    except (AttributeError, IndexError):
                        handedness = None

                last_finger_count, finger_states = count_fingers_with_details(hand_lms.landmark, handedness)

                # Draw hand connections (skeleton) without landmark dots
                connection_drawing_spec = mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2)
                mp_drawing.draw_landmarks(
                    frame,
                    hand_lms,
                    mp_hands.HAND_CONNECTIONS,
                    landmark_drawing_spec=mp_drawing.DrawingSpec(color=(0, 0, 0), thickness=0, circle_radius=0),
                    connection_drawing_spec=connection_drawing_spec,
                )

                # Draw red dots only on extended finger tips
                h, w, _ = frame.shape
                finger_tip_indices = {
                    "thumb": 4,
                    "index": 8,
                    "middle": 12,
                    "ring": 16,
                    "pinky": 20,
                }

                for finger_name, is_extended in finger_states.items():
                    if is_extended:
                        tip_idx = finger_tip_indices[finger_name]
                        landmark = hand_lms.landmark[tip_idx]
                        cx, cy = int(landmark.x * w), int(landmark.y * h)
                        cv2.circle(frame, (cx, cy), 8, (0, 0, 255), -1)  # Red filled circle

            # ---- Overlay UI -------------------------------------------------
            frame = _draw_status_panel(
                frame,
                stage,
                last_finger_count,
                first_num,
                second_num,
                no_hand,
                FONT_PATH,
            )
            if stage == Stage.RESULTS and first_num is not None and second_num is not None:
                frame = _draw_results_panel(frame, first_num, second_num, FONT_PATH)

            cv2.imshow("Hand-Gesture Calculator", frame)
            cv2.setWindowProperty("Hand-Gesture Calculator", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):  # Q or ESC
                break
            elif key == ord(" "):  # SPACE -- confirm
                if stage == Stage.CAPTURE_FIRST:
                    first_num = last_finger_count
                    stage = Stage.CAPTURE_SECOND
                    print(f"[INFO] First operand captured: {first_num}")
                    speak_async(f"First number is {first_num}")
                elif stage == Stage.CAPTURE_SECOND:
                    second_num = last_finger_count
                    stage = Stage.RESULTS
                    results = all_operations(first_num, second_num)
                    print(
                        f"[INFO] Second operand captured: {second_num}; "
                        f"results: {results}"
                    )
                    speak_async(f"Second number is {second_num}")
                    # Speak the calculation results
                    result_text = f"{first_num} plus {second_num} equals {results['+']}, "
                    result_text += f"{first_num} minus {second_num} equals {results['-']}, "
                    result_text += f"{first_num} times {second_num} equals {results['*']}, "
                    if results['/'] == "undefined":
                        result_text += f"division by zero"
                    else:
                        result_text += f"{first_num} divided by {second_num} equals {results['/']}"
                    speak_async(result_text)
                # In RESULTS stage, SPACE is a no-op (use R to capture again).
            elif key == ord("r"):  # R -- reset
                stage = Stage.CAPTURE_FIRST
                first_num = None
                second_num = None
                last_finger_count = 0
                print("[INFO] Reset -- back to stage 1/3.")
                speak_async("Reset")
    finally:
        hands.close()
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Clean shutdown complete.")


if __name__ == "__main__":
    run()
