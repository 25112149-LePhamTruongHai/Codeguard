"""F1: sinh và kiểm tra mã định danh. Đầu vào là chuỗi, bỏ qua dấu cách và gạch nối."""
import re

from ._tables import IBAN_LENGTHS


def _clean(s: str, pattern: str) -> str:
    s = s.replace(" ", "").replace("-", "").upper()
    if not re.fullmatch(pattern, s):
        raise ValueError(f"định dạng không hợp lệ: {s!r}")
    return s


def _ok(fn, *args) -> bool:
    try:
        return fn(*args)
    except ValueError:
        return False


def isbn10_check(body: str) -> str:
    body = _clean(body, r"[0-9]{9}")
    r = sum(i * int(c) for i, c in enumerate(body, 1)) % 11
    return "X" if r == 10 else str(r)


def isbn10_valid(code: str) -> bool:
    return _ok(lambda: (c := _clean(code, r"[0-9]{9}[0-9X]"))[-1] == isbn10_check(c[:-1]))


def ean13_check(body: str) -> str:
    body = _clean(body, r"[0-9]{12}")
    return str(-sum((3 if i % 2 else 1) * int(c) for i, c in enumerate(body)) % 10)


def ean13_valid(code: str) -> bool:
    return _ok(lambda: (c := _clean(code, r"[0-9]{13}"))[-1] == ean13_check(c[:-1]))


def isbn13_check(body: str) -> str:
    body = _clean(body, r"97[89][0-9]{9}")
    return ean13_check(body)


def isbn13_valid(code: str) -> bool:
    return _ok(lambda: (c := _clean(code, r"97[89][0-9]{10}"))[-1] == ean13_check(c[:-1]))


def _luhn_sum(s: str) -> int:
    total = 0
    for i, c in enumerate(reversed(s)):
        d = int(c) * (2 if i % 2 else 1)
        total += d - 9 if d > 9 else d
    return total


def luhn_check(body: str) -> str:
    return str(-_luhn_sum(_clean(body, r"[0-9]+") + "0") % 10)


def luhn_valid(code: str) -> bool:
    return _ok(lambda: _luhn_sum(_clean(code, r"[0-9]{2,}")) % 10 == 0)


def _iban_int(s: str) -> int:
    return int("".join(str(int(c, 36)) for c in s))


def _iban_length(country: str) -> int:
    if country not in IBAN_LENGTHS:
        raise ValueError(f"mã nước không có trong danh bạ IBAN: {country!r}")
    return IBAN_LENGTHS[country]


def iban_check(country: str, bban: str) -> str:
    country = _clean(country, r"[A-Z]{2}")
    bban = _clean(bban, r"[0-9A-Z]{1,30}")
    if len(bban) + 4 != _iban_length(country):
        raise ValueError(f"IBAN của {country} phải dài {_iban_length(country)} ký tự")
    return f"{98 - _iban_int(bban + country + '00') % 97:02d}"


def iban_valid(code: str) -> bool:
    """Kiểm tra độ dài theo nước và mod 97 (chưa kiểm tra định dạng chi tiết BBAN)."""
    def run():
        c = _clean(code, r"[A-Z]{2}[0-9]{2}[0-9A-Z]{1,30}")
        return (len(c) == _iban_length(c[:2]) and 2 <= int(c[2:4]) <= 98
                and _iban_int(c[4:] + c[:4]) % 97 == 1)
    return _ok(run)


# Verhoeff: nhóm nhị diện D5
def _d5(a: int, b: int) -> int:
    if a < 5:
        return (a + b) % 5 if b < 5 else 5 + (a + b) % 5
    return 5 + (a - b) % 5 if b < 5 else (a - b) % 5


_SIGMA = (1, 5, 7, 6, 2, 8, 3, 0, 9, 4)
_P = [tuple(range(10))]
for _ in range(7):
    _P.append(tuple(_SIGMA[x] for x in _P[-1]))


def _verhoeff(s: str) -> int:
    c = 0
    for i, ch in enumerate(reversed(s)):
        c = _d5(c, _P[i % 8][int(ch)])
    return c


def verhoeff_check(body: str) -> str:
    c = _verhoeff(_clean(body, r"[0-9]+") + "0")
    return str(c if c == 0 or c >= 5 else 5 - c)


def verhoeff_valid(code: str) -> bool:
    return _ok(lambda: _verhoeff(_clean(code, r"[0-9]{2,}")) == 0)


# Mã tự chọn: ISSN
def issn_check(body: str) -> str:
    body = _clean(body, r"[0-9]{7}")
    r = -sum((8 - i) * int(c) for i, c in enumerate(body)) % 11
    return "X" if r == 10 else str(r)


def issn_valid(code: str) -> bool:
    return _ok(lambda: (c := _clean(code, r"[0-9]{7}[0-9X]"))[-1] == issn_check(c[:-1]))
