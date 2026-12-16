"""Arithmetic helpers for the hand-gesture calculator.

The module exposes a single pure function :func:`all_operations` that performs
the four elementary arithmetic operations on two integer operands and returns
them in a dictionary.  Division by zero is handled gracefully by returning the
string ``"undefined"`` instead of raising ``ZeroDivisionError``.
"""

from __future__ import annotations

from typing import Dict, Union

# Public type alias for the operation result map.
ArithResult = Dict[str, Union[float, str]]


def all_operations(x: int, y: int) -> ArithResult:
    """Return the results of all elementary operations on ``x`` and ``y``.

    Parameters
    ----------
    x:
        First integer operand (typically the finger count captured first).
    y:
        Second integer operand.

    Returns
    -------
    dict[str, float | str]
        A dictionary with the following keys::

            {
                "+": x + y,            # int, but satisfies float too
                "-": x - y,
                "*": x * y,
                "/": x / y  or  "undefined"   # float, or string when y == 0
                "%": x % y  or  "undefined"   # modulo, or string when y == 0
                "//": x // y  or  "undefined"  # floor division, or string when y == 0
                "**": x ** y            # exponentiation
            }

    Notes
    -----
    * ``+``, ``-``, ``*`` always return integers (which are valid ``float``
      substitutes in Python's numeric tower).
    * ``/``, ``%``, ``//`` return a ``float`` or ``int`` for valid divisors,
      and the exact string ``"undefined"`` when ``y == 0`` -- never raises
      ``ZeroDivisionError``.
    * ``**`` returns an integer or float depending on the operands.

    Examples
    --------
    >>> all_operations(2, 5)
    {'+': 7, '-': -3, '*': 10, '/': 0.4, '%': 2, '//': 0, '**': 32}
    >>> all_operations(5, 0)["/"]
    'undefined'
    """
    return {
        "+": x + y,
        "-": x - y,
        "*": x * y,
        "/": (x / y) if y != 0 else "undefined",
        "%": (x % y) if y != 0 else "undefined",
        "//": (x // y) if y != 0 else "undefined",
        "**": x ** y,
    }
