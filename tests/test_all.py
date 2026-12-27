import os
import random
import zlib

import pytest

from codeguard import checkdigit as cd, hamming
from codeguard.crc import CRC, CRC32


def digits(n):
    return "".join(random.choice("0123456789") for _ in range(n))


SCHEMES = [
    (9, cd.isbn10_check, cd.isbn10_valid), (12, cd.ean13_check, cd.ean13_valid),
    (15, cd.luhn_check, cd.luhn_valid), (11, cd.verhoeff_check, cd.verhoeff_valid),
    (7, cd.issn_check, cd.issn_valid),
]


@pytest.mark.parametrize("n,check,valid", SCHEMES)
def test_single_errors(n, check, valid):
    random.seed(1)
    for _ in range(100):
        body = digits(n)
        code = body + check(body)
        assert valid(code)
        for i, old in enumerate(code):
            for new in "0123456789":
                if new != old:
                    assert not valid(code[:i] + new + code[i + 1:])


def undetected_swaps(n, check, valid):
    random.seed(2)
    found = set()
    for _ in range(3000):
        body = digits(n)
        c = body + check(body)
        for i in range(len(c) - 1):
            a, b = c[i], c[i + 1]
            if a != b and valid(c[:i] + b + a + c[i + 2:]):
                found.add(frozenset((int(a), int(b))))
    return found


def test_transpositions():
    isbn, ean, luhn, verhoeff, issn = (undetected_swaps(*s) for s in SCHEMES)
    assert not isbn and not verhoeff and not issn
    assert ean == {frozenset((a, a + 5)) for a in range(5)}
    assert luhn == {frozenset((0, 9))}


def test_known_values():
    assert cd.isbn10_valid("0-306-40615-2")
    assert cd.isbn13_valid("978-0-306-40615-7")
    assert cd.iban_valid("GB82 WEST 1234 5698 7654 32")
    assert cd.iban_check("GB", "WEST12345698765432") == "82"
    assert cd.verhoeff_check("236") == "3"


@pytest.mark.parametrize("ext", [False, True])
def test_hamming(ext):
    n = 8 if ext else 7
    for d in range(16):
        w = hamming.encode(d, ext)
        assert hamming.decode(w, ext) == (d, None)
        for i in range(n):
            assert hamming.decode(w ^ 1 << i, ext) == (d, i + 1)
            if ext:
                for j in range(i + 1, n):
                    with pytest.raises(ValueError):
                        hamming.decode(w ^ 1 << i ^ 1 << j, True)


MODELS = [  # tham số, giá trị kiểm tra của b"123456789"
    (CRC32, 0xCBF43926),
    (CRC(16, 0x1021, 0xFFFF), 0x29B1),
    (CRC(16, 0x8005, 0, True, True), 0xBB3D),
    (CRC(8, 0x07), 0xF4),
    (CRC(5, 0x05, 0x1F, True, True, 0x1F), 0x19),
]


@pytest.mark.parametrize("m,expected", MODELS)
def test_crc(m, expected):
    assert m.bitwise(b"123456789") == m.table(b"123456789") == expected
    random.seed(3)
    for _ in range(100):
        a, b = os.urandom(random.randrange(40)), os.urandom(random.randrange(40))
        assert m.table(a + b) == m.bitwise(a + b) == m.combine(m.table(a), m.table(b), len(b))


def test_crc_zlib():
    for _ in range(1000):
        data = os.urandom(random.randrange(100))
        assert CRC32.table(data) == zlib.crc32(data)


@pytest.mark.parametrize("call", [lambda: hamming.encode(16), lambda: hamming.encode(-1),
                                  lambda: hamming.decode(128), lambda: hamming.decode(256, True)])
def test_hamming_bounds(call):
    with pytest.raises(ValueError):
        call()
