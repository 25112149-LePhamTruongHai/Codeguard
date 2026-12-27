"""R3: kiểm thử thuộc tính cho các bất biến đã chứng minh (T1-T6)."""
from hypothesis import assume, given, settings, strategies as st

from codeguard import checkdigit as cd, hamming, lt, rs
from codeguard.crc import CRC32

settings.register_profile("repro", derandomize=True, deadline=None, max_examples=150)
settings.load_profile("repro")


def digits(n):
    return st.text("0123456789", min_size=n, max_size=n)


def replace(code, i, new):
    return code[:i] + new + code[i + 1:]


def swap(code, i):
    return code[:i] + code[i + 1] + code[i] + code[i + 2:]


@given(digits(9), st.integers(0, 8))
def test_t1_isbn10(body, i):
    code = body + cd.isbn10_check(body)
    assert cd.isbn10_valid(code)
    assume(code[i] != code[i + 1])
    assert not cd.isbn10_valid(swap(code, i))
    assert not cd.isbn10_valid(replace(code, i, str((int(code[i]) + 1) % 10)))


@given(digits(12), st.integers(0, 11))
def test_t2_ean13(body, i):
    code = body + cd.ean13_check(body)
    a, b = int(code[i]), int(code[i + 1])
    assume(a != b)
    assert cd.ean13_valid(swap(code, i)) == (abs(a - b) == 5)


@given(digits(15), st.integers(0, 14))
def test_t2_luhn(body, i):
    code = body + cd.luhn_check(body)
    a, b = code[i], code[i + 1]
    assume(a != b)
    assert cd.luhn_valid(swap(code, i)) == ({a, b} == {"0", "9"})


@given(digits(11), st.integers(0, 10), st.integers(1, 9))
def test_t3_verhoeff(body, i, delta):
    code = body + cd.verhoeff_check(body)
    assert cd.verhoeff_valid(code)
    assert not cd.verhoeff_valid(replace(code, i, str((int(code[i]) + delta) % 10)))
    assume(code[i] != code[i + 1])
    assert not cd.verhoeff_valid(swap(code, i))


@given(st.integers(0, 15), st.integers(0, 15))
def test_t4_distance(a, b):
    assume(a != b)
    for extended, d in ((False, 3), (True, 4)):
        assert (hamming.encode(a, extended) ^ hamming.encode(b, extended)).bit_count() >= d


@given(st.binary(min_size=4, max_size=64), st.integers(0, 2**31), st.data())
def test_t5_burst(data, pattern, draw):
    shift = draw.draw(st.integers(0, len(data) * 8 - 32))
    error = (pattern | 1) << shift
    bad = bytes(x ^ y for x, y in zip(data, error.to_bytes(len(data), "little")))
    assert CRC32.table(bad) != CRC32.table(data)


@given(st.binary(max_size=64), st.binary(max_size=64))
def test_t5_combine(a, b):
    assert CRC32.combine(CRC32.table(a), CRC32.table(b), len(b)) == CRC32.table(a + b)


@given(st.binary(min_size=1, max_size=40), st.integers(2, 16), st.data())
def test_t6_reed_solomon(data, nsym, draw):
    word = rs.encode(data, nsym)
    f = draw.draw(st.integers(0, nsym))
    t = draw.draw(st.integers(0, (nsym - f) // 2))
    assume(t + f <= len(word))
    positions = draw.draw(st.lists(st.integers(0, len(word) - 1), min_size=t + f, max_size=t + f, unique=True))
    bad = bytearray(word)
    for p in positions:
        bad[p] ^= draw.draw(st.integers(1, 255))
    assert rs.decode(bytes(bad), nsym, positions[t:]) == data


@given(st.binary(min_size=1, max_size=200), st.integers(1, 16))
def test_lt_roundtrip(data, size):
    blocks = lt.split(data, size)
    k = len(blocks)
    received = [(s, lt.symbol(blocks, s)) for s in range(12 * k + 60)]
    assert lt.decode(received, k, size, len(data)) == data
    assert lt.decode([], k, size, len(data)) is None
