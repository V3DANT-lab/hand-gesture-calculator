# Hand-Gesture Calculator

A real-time webcam app that turns your fingers into a calculator. Show a number
of raised fingers, press **SPACE** to capture the first operand, repeat for the
second operand, and the app instantly displays **all four arithmetic
operations** on screen with an antialiased TrueType font.

## What it does

Using your webcam, [MediaPipe Hands](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)
detects one hand, counts the raised fingers (0&ndash;5), and feeds that count
into a four-operation calculator. Example workflow:

1. Show **2 fingers** (index + middle) &rarr; press `SPACE`.
2. Show **5 fingers** (full hand) &rarr; press `SPACE`.
3. The screen now shows:

   ```
   2 + 5 = 7
   2 - 5 = -3
   2 × 5 = 10
   2 ÷ 5 = 0.4
   ```

If you divide by zero, the `÷` line prints **`undefined`** in red instead of
crashing.

## Prerequisites

- **Python 3.10 or 3.11** (3.12 also works). MediaPipe 0.10.x supports
  3.9&ndash;3.12 only &mdash; **Python 3.13 is NOT supported**.
- A working webcam (built-in laptop camera is fine).
- `pip`, and the ability to create a virtual environment.

## Setup

### macOS

```bash
cd hand_gesture_calculator
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
./run.sh        # or: python main.py
```

### Linux

```bash
cd hand_gesture_calculator
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
./run.sh        # or: python main.py
```

> On a headless server without a GUI you will not see the window &mdash; run on
> a machine with a display, or forward X11.

### Windows

```bat
cd hand_gesture_calculator
python -m venv venv
venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
run.bat         :: or: python main.py
```

## How to run

After setup, just run the launcher:

- **macOS / Linux:** `./run.sh`
- **Windows:** `run.bat`

Or, with the venv already active:

```bash
python main.py
```

## Controls

| Key       | Action                                                            |
| --------- | ---------------------------------------------------------------- |
| `SPACE`   | Confirm the current finger count as the operand for this stage. |
| `R`       | Reset &mdash; go back to stage 1 and clear captured operands.   |
| `Q` / `ESC` | Quit the app.                                                  |

The state machine has three stages:

1. **Stage 1/3** &mdash; capture the **first** operand.
2. **Stage 2/3** &mdash; capture the **second** operand.
3. **Stage 3/3** &mdash; show all four operations (`+`, `&minus;`, `×`, `÷`).

## Running the tests

With the venv active:

```bash
pytest -q
```

The tests pin the exact arithmetic contract of `utils.calculator.all_operations`,
including the graceful division-by-zero behaviour.

## Troubleshooting

| Symptom                                          | Fix                                                                                          |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------- |
| **MediaPipe fails to install / import**          | You are probably on Python 3.13. Downgrade to **3.11** and recreate the venv.                |
| **Webcam does not open / black window**          | Change `WEBCAM_INDEX = 0` to `1` (or `2`) at the top of `main.py`.                           |
| **`Font not found` warning / ugly bitmap text**  | Drop a `DejaVuSans.ttf` into `assets/font.ttf`. The renderer falls back to PIL default otherwise. |
| **Finger count flickers when hand is hidden**    | By design, the last valid count is kept. Press `R` to reset to 0.                            |
| **Landmarks drawn on wrong side of the frame**   | The frame is mirrored horizontally for a natural feel; counting logic is orientation-agnostic. |

## Project layout

```
hand_gesture_calculator/
├── main.py                  # orchestration / OpenCV loop / state machine
├── utils/
│   ├── __init__.py
│   ├── finger_counter.py    # count_fingers(hand_landmarks, handedness) -> int
│   ├── calculator.py        # all_operations(x, y) -> dict
│   └── text_renderer.py     # draw_text_pil(frame, lines, font_path, size) -> frame
├── tests/
│   ├── __init__.py
│   └── test_calculator.py
├── assets/
│   └── font.ttf             # bundled DejaVuSans (override freely)
├── requirements.txt
├── .gitignore
├── README.md
├── run.sh                   # macOS/Linux launcher
└── run.bat                  # Windows launcher
```
