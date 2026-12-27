import os
import zlib

import pytest

pytest.importorskip("numba")
from codeguard import fast
from codeguard.crc import CRC, CRC32

MODELS = [CRC32, CRC(5, 0x05, 0x1F, True, True, 0x1F), CRC(8, 0x07), CRC(12, 0x80F, 0, False, True),
          CRC(16, 0x1021, 0xFFFF), CRC(64, 0x42F0E1EBA9EA3693, (1 << 64) - 1, True, True, (1 << 64) - 1)]


@pytest.mark.parametrize("model", MODELS)
def test_same_as_reference(model):
    for size in list(range(40)) + [1000]:
        data = os.urandom(size)
        assert fast.table(model, data) == fast.slicing8(model, data) == model.bitwise(data)


def test_zlib():
    data = os.urandom(10_000)
    assert fast.slicing8(CRC32, data) == zlib.crc32(data)


def test_width_limit():
    with pytest.raises(ValueError):
        fast.table(CRC(82, 1), b"a")


@pytest.mark.filterwarnings("ignore::RuntimeWarning")
@pytest.mark.parametrize("model", MODELS)
def test_kernels_without_jit(model):
    """Chạy lõi ở dạng Python để công cụ đo độ phủ nhìn thấy các dòng lệnh."""
    data = bytes(range(21))
    for refl, norm in ((fast._table_refl, fast._table_norm), (fast._slice_refl, fast._slice_norm)):
        assert fast._run(model, data, refl.py_func, norm.py_func) == model.bitwise(data)
