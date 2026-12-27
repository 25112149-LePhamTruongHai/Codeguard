"""F2: Hamming (7,4) và (8,4). Bit thứ i-1 của từ mã là vị trí i; bit 7 là chẵn lẻ tổng."""

_DATA_POS = (3, 5, 6, 7)


def _syndrome(word: int) -> int:
    s = 0
    for pos in range(1, 8):
        if word >> (pos - 1) & 1:
            s ^= pos
    return s


def encode(data: int, extended: bool = False) -> int:
    if not 0 <= data < 16:
        raise ValueError("dữ liệu phải gồm 4 bit")
    word = 0
    for i, pos in enumerate(_DATA_POS):
        word |= (data >> i & 1) << (pos - 1)
    s = _syndrome(word)
    for p in (1, 2, 4):
        if s & p:
            word |= 1 << (p - 1)
    if extended:
        word |= (word.bit_count() & 1) << 7
    return word


def decode(word: int, extended: bool = False) -> tuple[int, int | None]:
    """Trả về (dữ liệu, vị trí đã sửa hoặc None). Báo ValueError khi phát hiện 2 lỗi."""
    if not 0 <= word < (256 if extended else 128):
        raise ValueError("từ mã sai độ dài")
    s = _syndrome(word)
    pos = s or None
    if extended:
        odd = word.bit_count() & 1
        if s and not odd:
            raise ValueError("phát hiện 2 lỗi, không sửa được")
        if odd and not s:
            pos = 8
    if pos:
        word ^= 1 << (pos - 1)
    data = sum((word >> (p - 1) & 1) << i for i, p in enumerate(_DATA_POS))
    return data, pos
