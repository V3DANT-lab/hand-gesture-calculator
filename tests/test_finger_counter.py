"""Unit tests for :func:`utils.finger_counter.count_fingers_with_details`."""

from utils.finger_counter import count_fingers, count_fingers_with_details, Landmark


def test_count_fingers_with_details_all_extended() -> None:
    """Test with all fingers extended."""
    landmarks = [Landmark(0, 0, 0) for _ in range(21)]
    # Set up extended fingers: tips above PIPs (lower y values)
    # Thumb is extended horizontally (farther from MCP in x direction)
    landmarks[2].x = 0.5  # thumb MCP
    landmarks[3].x = 0.6  # thumb IP
    landmarks[4].x = 0.8  # thumb tip (extended)
    landmarks[8].y = 0.1  # index tip
    landmarks[6].y = 0.3  # index PIP
    landmarks[12].y = 0.1  # middle tip
    landmarks[10].y = 0.3  # middle PIP
    landmarks[16].y = 0.1  # ring tip
    landmarks[14].y = 0.3  # ring PIP
    landmarks[20].y = 0.1  # pinky tip
    landmarks[18].y = 0.3  # pinky PIP

    count, states = count_fingers_with_details(landmarks)
    assert count == 5
    assert states["thumb"] == True
    assert states["index"] == True
    assert states["middle"] == True
    assert states["ring"] == True
    assert states["pinky"] == True


def test_count_fingers_with_details_none_extended() -> None:
    """Test with no fingers extended."""
    landmarks = [Landmark(0, 0, 0) for _ in range(21)]
    # Set up folded fingers: tips below PIPs (higher y values for non-thumb)
    # Thumb is folded (tip closer to MCP in x direction)
    landmarks[2].x = 0.5  # thumb MCP
    landmarks[3].x = 0.6  # thumb IP
    landmarks[4].x = 0.55  # thumb tip (folded - closer to MCP than IP)
    landmarks[8].y = 0.3  # index tip
    landmarks[6].y = 0.1  # index PIP
    landmarks[12].y = 0.3  # middle tip
    landmarks[10].y = 0.1  # middle PIP
    landmarks[16].y = 0.3  # ring tip
    landmarks[14].y = 0.1  # ring PIP
    landmarks[20].y = 0.3  # pinky tip
    landmarks[18].y = 0.1  # pinky PIP

    count, states = count_fingers_with_details(landmarks)
    assert count == 0
    assert states["thumb"] == False
    assert states["index"] == False
    assert states["middle"] == False
    assert states["ring"] == False
    assert states["pinky"] == False


def test_count_fingers_with_details_partial() -> None:
    """Test with some fingers extended."""
    landmarks = [Landmark(0, 0, 0) for _ in range(21)]
    # Only index and middle extended
    landmarks[2].x = 0.5  # thumb MCP
    landmarks[3].x = 0.6  # thumb IP
    landmarks[4].x = 0.55  # thumb tip (folded)
    landmarks[8].y = 0.1  # index tip (extended)
    landmarks[6].y = 0.3  # index PIP
    landmarks[12].y = 0.1  # middle tip (extended)
    landmarks[10].y = 0.3  # middle PIP
    landmarks[16].y = 0.3  # ring tip (folded)
    landmarks[14].y = 0.1  # ring PIP
    landmarks[20].y = 0.3  # pinky tip (folded)
    landmarks[18].y = 0.1  # pinky PIP

    count, states = count_fingers_with_details(landmarks)
    assert count == 2
    assert states["thumb"] == False
    assert states["index"] == True
    assert states["middle"] == True
    assert states["ring"] == False
    assert states["pinky"] == False


def test_count_fingers_backward_compatibility() -> None:
    """Ensure count_fingers still works and returns same value as count_fingers_with_details."""
    landmarks = [Landmark(0, 0, 0) for _ in range(21)]
    # Set up 3 extended fingers (thumb, index, middle)
    landmarks[2].x = 0.5  # thumb MCP
    landmarks[3].x = 0.6  # thumb IP
    landmarks[4].x = 0.8  # thumb tip (extended)
    landmarks[8].y = 0.1  # index tip (extended)
    landmarks[6].y = 0.3  # index PIP
    landmarks[12].y = 0.1  # middle tip (extended)
    landmarks[10].y = 0.3  # middle PIP
    landmarks[16].y = 0.3  # ring tip (folded)
    landmarks[14].y = 0.1  # ring PIP
    landmarks[20].y = 0.3  # pinky tip (folded)
    landmarks[18].y = 0.1  # pinky PIP

    count_simple = count_fingers(landmarks)
    count_detailed, _ = count_fingers_with_details(landmarks)
    assert count_simple == count_detailed == 3


def test_count_fingers_with_details_none_input() -> None:
    """Test with None input."""
    count, states = count_fingers_with_details(None)
    assert count == 0
    assert all(v == False for v in states.values())


def test_count_fingers_with_details_insufficient_landmarks() -> None:
    """Test with insufficient landmarks."""
    landmarks = [Landmark(0, 0, 0) for _ in range(10)]  # Less than 21
    count, states = count_fingers_with_details(landmarks)
    assert count == 0
    assert all(v == False for v in states.values())
