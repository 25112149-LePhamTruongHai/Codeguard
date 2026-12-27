"""Hướng mở rộng: mã đài phun LT (Luby 2002) cho kênh xóa.

Mỗi ký hiệu là (seed, XOR của một số khối nguồn). Bên nhận dựng lại tập khối từ seed
và giải bằng thuật toán bóc dần (peeling).
"""
import math
import random
from functools import lru_cache
from itertools import accumulate


@lru_cache(maxsize=64)
def _cumulative(k: int, c: float = 0.1, delta: float = 0.5) -> tuple[float, ...]:
    """Phân phối robust soliton dạng cộng dồn trên bậc 1..k."""
    r = c * math.log(k / delta) * math.sqrt(k)
    spike = max(1, min(k, round(k / r)))
    weights = []
    for d in range(1, k + 1):
        w = 1 / k if d == 1 else 1 / (d * (d - 1))
        if d < spike:
            w += r / (d * k)
        elif d == spike:
            w += r * max(math.log(r / delta), 0) / k
        weights.append(w)
    return tuple(accumulate(weights))


def neighbors(seed: int, k: int) -> list[int]:
    rng = random.Random(seed)
    degree = rng.choices(range(1, k + 1), cum_weights=_cumulative(k))[0]
    return rng.sample(range(k), degree)


def split(data: bytes, block_size: int) -> list[int]:
    if block_size < 1 or not data:
        raise ValueError("cần dữ liệu khác rỗng và block_size >= 1")
    return [int.from_bytes(data[i:i + block_size].ljust(block_size, b"\0"), "big")
            for i in range(0, len(data), block_size)]


def symbol(blocks: list[int], seed: int) -> int:
    value = 0
    for i in neighbors(seed, len(blocks)):
        value ^= blocks[i]
    return value


def decode(symbols: list[tuple[int, int]], k: int, block_size: int, length: int) -> bytes | None:
    """symbols: các cặp (seed, giá trị) nhận được. Trả về None nếu chưa đủ để giải."""
    values: list[int] = []
    pending: list[set[int]] = []
    users: list[list[int]] = [[] for _ in range(k)]
    for seed, value in symbols:
        index = len(values)
        links = set(neighbors(seed, k))
        values.append(value)
        pending.append(links)
        for i in links:
            users[i].append(index)
    ripple = [i for i, links in enumerate(pending) if len(links) == 1]
    blocks: dict[int, int] = {}
    while ripple and len(blocks) < k:
        s = ripple.pop()
        if len(pending[s]) != 1:
            continue
        block = next(iter(pending[s]))
        blocks[block] = values[s]
        for other in users[block]:
            if block in pending[other]:
                pending[other].remove(block)
                values[other] ^= blocks[block]
                if len(pending[other]) == 1:
                    ripple.append(other)
    if len(blocks) < k:
        return None
    return b"".join(blocks[i].to_bytes(block_size, "big") for i in range(k))[:length]
