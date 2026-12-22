"""The rule for a new parent PIN.

Sign-in does not apply it, so parents whose PIN is older than the rule can
still enter. They meet the rule the next time the PIN is changed.
"""

PIN_MIN_DIGITS = 6
_RUNS = "01234567890123456789"


def checked_pin(raw: str) -> str:
    """Return the PIN to store, or raise ValueError with text for the screen."""
    pin = raw.strip()
    if not (pin.isascii() and pin.isdigit()):
        raise ValueError("رمز الدخول يجب أن يكون أرقاماً")
    if len(pin) < PIN_MIN_DIGITS:
        raise ValueError(f"رمز الدخول يجب أن يكون {PIN_MIN_DIGITS} أرقام على الأقل")
    if len(set(pin)) < 3 or pin in _RUNS or pin[::-1] in _RUNS:
        raise ValueError("رمز الدخول سهل التخمين. اختر رمزاً آخر")
    return pin
