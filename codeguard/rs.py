"""F4: Reed–Solomon trên GF(2^8), đa thức 0x11D, alpha = 2, g(x) = tích (x - alpha^i), i từ 0.

Từ mã là bytes, byte đầu là hệ số bậc cao nhất.
"""

EXP = [0] * 510
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = EXP[_i + 255] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D


class RSError(ValueError):
    """Số lỗi và xóa vượt quá khả năng sửa."""


def mul(a: int, b: int) -> int:
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def div(a: int, b: int) -> int:
    if not b:
        raise ZeroDivisionError
    return EXP[LOG[a] - LOG[b] + 255] if a else 0


# Các hàm đa thức dưới đây lưu hệ số từ bậc THẤP đến cao (trừ generator dùng khi mã hóa).
def _poly_mul(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            r[i + j] ^= mul(a, b)
    return r


def _poly_eval(p, x):
    y = 0
    for c in reversed(p):
        y = mul(y, x) ^ c
    return y


def generator(nsym: int) -> list[int]:
    g = [1]  # bậc cao trước
    for i in range(nsym):
        g = _poly_mul(g, [1, EXP[i]])
    return g


def parity(data: bytes, nsym: int) -> bytes:
    """Byte sửa lỗi: phần dư của M(x)·x^nsym chia g(x). Dùng được cho khối của mã QR."""
    if nsym < 1 or len(data) + nsym > 255:
        raise ValueError("cần nsym >= 1 và n <= 255")
    g = generator(nsym)
    rem = [0] * nsym
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        for i in range(nsym):
            rem[i] ^= mul(g[i + 1], factor)
    return bytes(rem)


def encode(data: bytes, nsym: int) -> bytes:
    return bytes(data) + parity(data, nsym)


def _syndromes(word, nsym):
    high_first = list(reversed(word))
    return [_poly_eval(high_first, EXP[j]) for j in range(nsym)]


def decode(word: bytes, nsym: int, erasures=()) -> bytes:
    """Sửa t lỗi và f xóa với 2t + f <= nsym. Trả về phần dữ liệu."""
    n = len(word)
    if not 1 <= nsym < n <= 255:
        raise ValueError("độ dài không hợp lệ")
    erasures = set(erasures)
    if any(not 0 <= i < n for i in erasures):
        raise ValueError("vị trí xóa nằm ngoài từ mã")
    f = len(erasures)
    if f > nsym:
        raise RSError("quá nhiều vị trí xóa")
    s = _syndromes(word, nsym)
    if not any(s):
        return bytes(word[:-nsym])

    # Đa thức định vị xóa
    lam = [1]
    for i in erasures:
        lam = _poly_mul(lam, [1, EXP[n - 1 - i]])

    # Berlekamp–Massey, khởi tạo bằng đa thức định vị xóa
    b, length = lam[:], f
    for r in range(f, nsym):
        delta = 0
        for i in range(min(len(lam), r + 1)):
            delta ^= mul(lam[i], s[r - i])
        xb = [0] + b
        if not delta:
            b = xb
            continue
        size = max(len(lam), len(xb))
        new = [(lam[i] if i < len(lam) else 0) ^ (mul(delta, xb[i]) if i < len(xb) else 0)
               for i in range(size)]
        if 2 * length <= r + f:
            b = [div(c, delta) for c in lam]
            length = r + 1 + f - length
        else:
            b = xb
        lam = new

    while lam[-1] == 0:
        lam.pop()
    if len(lam) - 1 != length or 2 * length - f > nsym:
        raise RSError("không sửa được")

    # Tìm kiếm Chien
    found = [i for i in range(n) if _poly_eval(lam, EXP[255 - (n - 1 - i)]) == 0]
    if len(found) != length:
        raise RSError("không sửa được")

    # Công thức Forney
    omega = _poly_mul(s, lam)[:nsym]
    deriv = [lam[i] if i % 2 else 0 for i in range(1, len(lam))]
    out = bytearray(word)
    for i in found:
        x = EXP[n - 1 - i]
        x_inv = EXP[255 - (n - 1 - i)]
        out[i] ^= mul(x, div(_poly_eval(omega, x_inv), _poly_eval(deriv, x_inv)))
    if any(_syndromes(out, nsym)):
        raise RSError("không sửa được")
    return bytes(out[:-nsym])
