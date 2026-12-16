"""Unit tests for :func:`utils.calculator.all_operations`.

These tests pin the exact arithmetic contract of the app:

* ``+``, ``-``, ``*`` always return exact integers.
* ``/``, ``%``, ``//`` return a ``float`` or ``int`` for non-zero divisors,
  and the exact string ``"undefined"`` when the divisor is zero -- never raises.
* ``**`` returns exponentiation result.
"""

from utils.calculator import all_operations


def test_example_2_and_5() -> None:
    """The motivating example from the task spec: 2 and 5 -> all results."""
    assert all_operations(2, 5) == {"+": 7, "-": -3, "*": 10, "/": 0.4, "%": 2, "//": 0, "**": 32}


def test_division_by_zero() -> None:
    """Division by zero must yield ``"undefined"`` and never raise."""
    assert all_operations(5, 0)["/"] == "undefined"
    assert all_operations(0, 0)["/"] == "undefined"


def test_modulo_by_zero() -> None:
    """Modulo by zero must yield ``"undefined"`` and never raise."""
    assert all_operations(5, 0)["%"] == "undefined"
    assert all_operations(0, 0)["%"] == "undefined"


def test_floor_division_by_zero() -> None:
    """Floor division by zero must yield ``"undefined"`` and never raise."""
    assert all_operations(5, 0)["//"] == "undefined"
    assert all_operations(0, 0)["//"] == "undefined"


def test_all_combinations() -> None:
    """Exhaustively check every (x, y) pair with x, y in 0..5."""
    for x in range(6):
        for y in range(6):
            r = all_operations(x, y)
            assert r["+"] == x + y
            assert r["-"] == x - y
            assert r["*"] == x * y
            assert r["**"] == x ** y
            if y == 0:
                assert r["/"] == "undefined"
                assert r["%"] == "undefined"
                assert r["//"] == "undefined"
            else:
                assert abs(r["/"] - x / y) < 1e-12
                assert r["%"] == x % y
                assert r["//"] == x // y


def test_zero_operands() -> None:
    """Zero on either side still produces valid (non-raising) results."""
    assert all_operations(0, 5) == {"+": 5, "-": -5, "*": 0, "/": 0, "%": 0, "//": 0, "**": 0}


def test_division_returns_float() -> None:
    """``/`` must be a ``float`` (not a truncated ``int``) for valid divisors."""
    result = all_operations(5, 2)
    assert result["/"] == 2.5
    assert isinstance(result["/"], float)


def test_result_keys() -> None:
    """The result map must expose exactly the seven operator keys."""
    assert set(all_operations(3, 4).keys()) == {"+", "-", "*", "/", "%", "//", "**"}
