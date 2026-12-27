"""F4: chia khối, sinh byte sửa lỗi và đan xen theo ISO/IEC 18004."""
from itertools import chain, zip_longest

from . import rs
from ._tables import QR_BLOCKS


def blocks(data: bytes, version: int, level: str) -> tuple[list[bytes], list[bytes]]:
    """Trả về (các khối dữ liệu, các khối sửa lỗi).

    data là chuỗi byte dữ liệu đã gồm chỉ thị chế độ và byte đệm, đúng dung lượng.
    """
    try:
        spec = QR_BLOCKS[version, level]
    except KeyError:
        raise ValueError("version phải từ 1 đến 40, level là L, M, Q hoặc H") from None
    capacity = sum(count * k for count, _, k in spec)
    if len(data) != capacity:
        raise ValueError(f"cần đúng {capacity} byte dữ liệu")
    data_blocks, ec_blocks, offset = [], [], 0
    for count, n, k in spec:
        for _ in range(count):
            block = bytes(data[offset:offset + k])
            offset += k
            data_blocks.append(block)
            ec_blocks.append(rs.parity(block, n - k))
    return data_blocks, ec_blocks


def final_codewords(data: bytes, version: int, level: str) -> bytes:
    """Chuỗi byte cuối cùng: đan xen dữ liệu rồi đan xen byte sửa lỗi."""
    def interleave(parts):
        return (x for x in chain.from_iterable(zip_longest(*parts)) if x is not None)

    d, e = blocks(data, version, level)
    return bytes(chain(interleave(d), interleave(e)))
