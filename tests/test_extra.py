import os
import random

import pytest

from codeguard import checkdigit as cd, qr
from codeguard._tables import QR_BLOCKS
from codeguard.crc import CRC, CRC32

MODELS = [CRC32, CRC(5, 0x05, 0x1F, True, True, 0x1F), CRC(16, 0x1021, 0xFFFF),
          CRC(64, 0x42F0E1EBA9EA3693)]


@pytest.mark.parametrize("m", MODELS)
def test_slicing8(m):
    for size in list(range(40)) + [1000]:
        data = os.urandom(size)
        assert m.slicing8(data) == m.bitwise(data)


def test_iban_length():
    assert cd.iban_valid("GB82 WEST 1234 5698 7654 32")
    assert not cd.iban_valid("ZZ82WEST12345698765432")
    with pytest.raises(ValueError):
        cd.iban_check("GB", "WEST1234569876543")


def test_qr_matches_segno():
    """So với hàm ghép thông điệp của segno cho đủ 40 phiên bản, 4 mức."""
    pytest.importorskip("segno")
    from segno import consts, encoder

    levels = {"L": consts.ERROR_LEVEL_L, "M": consts.ERROR_LEVEL_M,
              "Q": consts.ERROR_LEVEL_Q, "H": consts.ERROR_LEVEL_H}
    random.seed(4)
    for (version, level), spec in QR_BLOCKS.items():
        data = bytes(random.randrange(256) for _ in range(sum(c * k for c, _, k in spec)))
        buff = encoder.Buffer()
        for byte in data:
            buff.append_bits(byte, 8)
        bits = list(encoder.make_final_message(version, levels[level], buff))
        ours = qr.final_codewords(data, version, level)
        theirs = bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(ours) * 8, 8))
        assert ours == theirs, (version, level)


def test_qr_bad_input():
    with pytest.raises(ValueError):
        qr.blocks(b"abc", 1, "M")
    with pytest.raises(ValueError):
        qr.blocks(b"", 41, "M")
