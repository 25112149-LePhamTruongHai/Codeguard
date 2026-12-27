import os
import random

import pytest

from codeguard import rs


def corrupt(word, t, f):
    """Tạo t lỗi và f xóa ở các vị trí khác nhau."""
    pos = random.sample(range(len(word)), t + f)
    bad = bytearray(word)
    for i in pos[:t]:
        bad[i] ^= random.randrange(1, 256)
    for i in pos[t:]:
        bad[i] = random.randrange(256)
    return bytes(bad), pos[t:]


def test_qr_known_block():
    data = bytes([32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17])
    assert list(rs.parity(data, 10)) == [196, 35, 39, 119, 235, 215, 231, 226, 93, 23]


def test_random_within_bound():
    random.seed(1)
    for _ in range(1500):
        k, nsym = random.randint(1, 60), random.randint(1, 20)
        data = os.urandom(k)
        f = random.randint(0, min(nsym, k + nsym))
        t = random.randint(0, min((nsym - f) // 2, k + nsym - f))
        bad, erased = corrupt(rs.encode(data, nsym), t, f)
        assert rs.decode(bad, nsym, erased) == data


def test_rs_255_223_limits():
    random.seed(2)
    for t, f in [(16, 0), (0, 32), (10, 12), (15, 2)]:
        for _ in range(20):
            data = os.urandom(223)
            bad, erased = corrupt(rs.encode(data, 32), t, f)
            assert rs.decode(bad, 32, erased) == data


def test_too_many_errors():
    random.seed(3)
    data = os.urandom(223)
    bad, _ = corrupt(rs.encode(data, 32), 40, 0)
    with pytest.raises(rs.RSError):
        rs.decode(bad, 32)


def test_match_reedsolo():
    reedsolo = pytest.importorskip("reedsolo")
    codec = reedsolo.RSCodec(32)
    for _ in range(200):
        data = os.urandom(223)
        assert rs.encode(data, 32) == bytes(codec.encode(data))


def test_invalid_input():
    with pytest.raises(ZeroDivisionError):
        rs.div(1, 0)
    with pytest.raises(ValueError):
        rs.parity(bytes(250), 10)
    word = rs.encode(b"abc", 4)
    with pytest.raises(ValueError):
        rs.decode(word, 0)
    with pytest.raises(ValueError):
        rs.decode(word, 4, [99])
    with pytest.raises(rs.RSError):
        rs.decode(word, 4, [0, 1, 2, 3, 4])
