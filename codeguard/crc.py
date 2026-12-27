"""F3: CRC tham số hóa theo mô hình RevEng (bản Python tham chiếu)."""
from dataclasses import dataclass
from functools import cached_property


def _reflect(x: int, n: int) -> int:
    return int(f"{x:0{n}b}"[::-1], 2)


_REV8 = bytes(_reflect(i, 8) for i in range(256))


@dataclass(frozen=True)
class CRC:
    width: int
    poly: int
    init: int = 0
    refin: bool = False
    refout: bool = False
    xorout: int = 0

    def _mulmod(self, a: int, b: int) -> int:
        """a(x)·b(x) mod G(x) trên F2."""
        r = 0
        for i in range(self.width - 1, -1, -1):
            r <<= 1
            if r >> self.width:
                r ^= (1 << self.width) | self.poly
            if b >> i & 1:
                r ^= a
        return r

    def _final(self, reg: int) -> int:
        return (_reflect(reg, self.width) if self.refout else reg) ^ self.xorout

    def bitwise(self, data: bytes) -> int:
        reg, top, mask = self.init, self.width - 1, (1 << self.width) - 1
        for byte in data:
            if self.refin:
                byte = _REV8[byte]
            for i in range(7, -1, -1):
                fb = (reg >> top ^ byte >> i) & 1
                reg = (reg << 1) & mask
                if fb:
                    reg ^= self.poly
        return self._final(reg)

    @cached_property
    def _table(self) -> list[int]:
        w = max(self.width, 8)
        poly = self.poly << (w - self.width)
        table = []
        for b in range(256):
            r = b << (w - 8)
            for _ in range(8):
                r = ((r << 1) ^ (poly if r >> (w - 1) else 0)) & ((1 << w) - 1)
            table.append(r)
        return table

    def table(self, data: bytes) -> int:
        w = max(self.width, 8)
        mask, table = (1 << w) - 1, self._table
        reg = self.init << (w - self.width)
        if self.refin:
            data = bytes(data).translate(_REV8)
        for byte in data:
            reg = ((reg << 8) & mask) ^ table[(reg >> (w - 8)) ^ byte]
        return self._final(reg >> (w - self.width))

    @cached_property
    def _slices(self) -> list[list[int]]:
        """T_k[b] = b·x^(8k+64) mod G, thanh ghi 64 bit căn trái."""
        mask = (1 << 64) - 1
        poly = self.poly << (64 - self.width)
        t0 = []
        for b in range(256):
            r = b << 56
            for _ in range(8):
                r = ((r << 1) ^ (poly if r >> 63 else 0)) & mask
            t0.append(r)
        tables = [t0]
        for _ in range(7):
            tables.append([((r << 8) & mask) ^ t0[r >> 56] for r in tables[-1]])
        return tables

    def slicing8(self, data: bytes) -> int:
        """Xử lý 8 byte mỗi bước; hỗ trợ bậc tối đa 64."""
        if self.width > 64:
            raise ValueError("slicing-by-8 chỉ hỗ trợ bậc <= 64")
        data = bytes(data)
        if self.refin:
            data = data.translate(_REV8)
        t0, t1, t2, t3, t4, t5, t6, t7 = self._slices
        reg = self.init << (64 - self.width)
        end = len(data) - len(data) % 8
        for i in range(0, end, 8):
            v = reg ^ int.from_bytes(data[i:i + 8], "big")
            reg = (t7[v >> 56] ^ t6[v >> 48 & 255] ^ t5[v >> 40 & 255] ^ t4[v >> 32 & 255]
                   ^ t3[v >> 24 & 255] ^ t2[v >> 16 & 255] ^ t1[v >> 8 & 255] ^ t0[v & 255])
        for byte in data[end:]:
            reg = ((reg << 8) & ((1 << 64) - 1)) ^ t0[(reg >> 56) ^ byte]
        return self._final(reg >> (64 - self.width))

    def combine(self, crc_a: int, crc_b: int, len_b: int) -> int:
        """CRC(A||B) từ CRC(A), CRC(B) và độ dài B (byte)."""
        def reg(c):
            c ^= self.xorout
            return _reflect(c, self.width) if self.refout else c

        # x^8 mod G, rồi lũy thừa len_b
        base = 1
        for _ in range(8):
            base <<= 1
            if base >> self.width:
                base ^= (1 << self.width) | self.poly
        shift, n = 1, len_b
        while n:
            if n & 1:
                shift = self._mulmod(shift, base)
            base = self._mulmod(base, base)
            n >>= 1
        return self._final(self._mulmod(reg(crc_a) ^ self.init, shift) ^ reg(crc_b))


CRC32 = CRC(32, 0x04C11DB7, 0xFFFFFFFF, True, True, 0xFFFFFFFF)
