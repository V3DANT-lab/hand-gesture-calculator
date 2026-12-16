"""Finger-counting helper based on MediaPipe Hands landmarks.

The module exposes a single public function :func:`count_fingers` that takes the
landmarks of a single detected hand and returns the number of raised fingers
(0..5).  The algorithm is intentionally *orientation-agnostic*: it does not
hard-code any assumption about the hand being "Left" or "Right", so it behaves
correctly even when the webcam image is mirrored.

Landmark indices follow the MediaPipe Hands model:
https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker
"""

from __future__ import annotations

from typing import Iterable, Sequence

# ---------------------------------------------------------------------------
# Named landmark indices -- MediaPipe Hands numbering.
# Using names instead of bare integers keeps the counting logic readable.
# ---------------------------------------------------------------------------
THUMB_TIP = 4
THUMB_IP = 3
THUMB_MCP = 2

INDEX_TIP = 8
INDEX_PIP = 6

MIDDLE_TIP = 12
MIDDLE_PIP = 10

RING_TIP = 16
RING_PIP = 14

PINKY_TIP = 20
PINKY_PIP = 18


class Landmark:
    """A minimal 3D landmark wrapper compatible with MediaPipe's NormalizedLandmark.

    MediaPipe returns objects with ``x``, ``y``, ``z`` attributes.  This class
    mirrors that shape so :func:`count_fingers` can be unit-tested with plain
    Python objects instead of protobuf messages.
    """

    __slots__ = ("x", "y", "z")

    def __init__(self, x: float, y: float, z: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"Landmark(x={self.x:.3f}, y={self.y:.3f}, z={self.z:.3f})"


def _is_finger_extended(tip: Landmark, pip: Landmark) -> bool:
    """Return ``True`` when a non-thumb finger is raised.

    In an image coordinate system *y grows downward*, so a finger pointing up
    has its tip *above* (smaller y) than its PIP joint.
    """
    return tip.y < pip.y


def _is_thumb_extended(tip: Landmark, ip: Landmark, mcp: Landmark) -> bool:
    """Return ``True`` when the thumb is extended.

    The thumb spreads sideways relative to the palm, so a horizontal-distance
    comparison is robust to both left and right hands, and to mirrored webcams.

    The thumb is considered extended when the tip is *farther* (in x) from the
    MCP than the IP joint is -- i.e. the thumb sticks out past the IP joint.
    """
    return abs(tip.x - mcp.x) > abs(ip.x - mcp.x)


def count_fingers(
    hand_landmarks: Sequence[Landmark] | Sequence[object],
    handedness: str | None = None,
) -> int:
    """Count raised fingers on a single detected hand.

    Parameters
    ----------
    hand_landmarks:
        Sequence of 21 MediaPipe landmarks (or any objects exposing ``x``/``y``
        attributes).  Only indices 2..20 are read.
    handedness:
        ``"Left"`` / ``"Right"`` label as reported by MediaPipe, **accepted for
        API completeness but ignored**.  The algorithm is orientation-agnostic.

    Returns
    -------
    int
        Number of raised fingers, in the inclusive range ``0..5``.
    """
    count, _ = count_fingers_with_details(hand_landmarks, handedness)
    return count


def count_fingers_with_details(
    hand_landmarks: Sequence[Landmark] | Sequence[object],
    handedness: str | None = None,
) -> tuple[int, dict[str, bool]]:
    """Count raised fingers and return details about which fingers are extended.

    Parameters
    ----------
    hand_landmarks:
        Sequence of 21 MediaPipe landmarks (or any objects exposing ``x``/``y``
        attributes).  Only indices 2..20 are read.
    handedness:
        ``"Left"`` / ``"Right"`` label as reported by MediaPipe, **accepted for
        API completeness but ignored**.  The algorithm is orientation-agnostic.

    Returns
    -------
    tuple[int, dict[str, bool]]
        A tuple containing:
        - Number of raised fingers (0..5)
        - Dictionary with keys 'thumb', 'index', 'middle', 'ring', 'pinky'
          indicating whether each finger is extended (True) or not (False)
    """
    # ``handedness`` is intentionally unused -- kept for forward compatibility
    # with callers that mirror MediaPipe's API.
    del handedness

    if hand_landmarks is None:
        return 0, {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}

    # Make sure the sequence has enough landmarks; missing data => 0 fingers.
    try:
        landmarks = list(hand_landmarks)
    except TypeError:
        return 0, {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}

    if len(landmarks) <= PINKY_TIP:
        return 0, {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}

    # Coerce to Landmark so plain tuples/dicts can be passed in tests too.
    def as_landmark(lm: object) -> Landmark:
        if isinstance(lm, Landmark):
            return lm
        if hasattr(lm, "x") and hasattr(lm, "y"):
            return Landmark(getattr(lm, "x"), getattr(lm, "y"), getattr(lm, "z", 0.0))
        # Accept any 2/3-length iterable as (x, y[, z]).
        if isinstance(lm, Sequence) and not isinstance(lm, (str, bytes)):
            coords = list(lm)
            if len(coords) >= 2:
                return Landmark(coords[0], coords[1], coords[2] if len(coords) > 2 else 0.0)
        raise TypeError(f"Unsupported landmark type: {type(lm)!r}")

    lm = [as_landmark(l) for l in landmarks]

    finger_states = {
        "thumb": _is_thumb_extended(lm[THUMB_TIP], lm[THUMB_IP], lm[THUMB_MCP]),
        "index": _is_finger_extended(lm[INDEX_TIP], lm[INDEX_PIP]),
        "middle": _is_finger_extended(lm[MIDDLE_TIP], lm[MIDDLE_PIP]),
        "ring": _is_finger_extended(lm[RING_TIP], lm[RING_PIP]),
        "pinky": _is_finger_extended(lm[PINKY_TIP], lm[PINKY_PIP]),
    }

    count = sum(finger_states.values())

    # Defensive clamp -- should always be in range, but guarantees the contract.
    count = max(0, min(5, count))

    return count, finger_states


def count_fingers_from_result(
    multi_hand_landmarks: Iterable[Sequence[object]] | None,
    multi_handedness: Sequence[str] | None = None,
) -> int:
    """Convenience wrapper: count fingers on the first hand of an MP result.

    Parameters
    ----------
    multi_hand_landmarks:
        ``results.multi_hand_landmarks`` from MediaPipe Hands -- an iterable of
        per-hand landmark lists.  Only the *first* hand is considered, since
        the app is configured with ``max_num_hands=1``.
    multi_handedness:
        Optional parallel list of handedness labels.

    Returns
    -------
    int
        Finger count for the first hand, or ``0`` if no hand is present.
    """
    if not multi_hand_landmarks:
        return 0
    try:
        first_hand = next(iter(multi_hand_landmarks))
    except StopIteration:
        return 0
    label: str | None = None
    if multi_handedness:
        try:
            first_label = multi_handedness[0]
            # MediaPipe wraps the label in a ``Classification`` object; unwrap
            # gracefully when given the raw protobuf-ish value.
            label = getattr(first_label, "classification", [first_label])
            label = getattr(label[0], "label", str(label[0])) if label else None
        except (IndexError, AttributeError, TypeError):
            label = None
    return count_fingers(first_hand, label)
