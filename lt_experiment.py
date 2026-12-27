"""Đo chi phí giải mã LT theo độ dài dữ liệu. Dùng: python lt_experiment.py"""
import random
import statistics
import time
from pathlib import Path

from codeguard import lt

BLOCK, TRIALS = 1024, 20


def trial(k, seed):
    rng = random.Random(seed)
    data = rng.randbytes(k * BLOCK)
    blocks = lt.split(data, BLOCK)
    received, next_seed, need = [], seed * 1_000_000, k
    while True:
        while len(received) < need:
            next_seed += 1
            if rng.random() < 0.3:  # kênh xóa mất 30% ký hiệu
                continue
            received.append((next_seed, lt.symbol(blocks, next_seed)))
        start = time.perf_counter()
        out = lt.decode(received, k, BLOCK, len(data))
        elapsed = time.perf_counter() - start
        if out is not None:
            assert out == data
            return len(received) / k, elapsed
        need += max(1, k // 50)


out = ["# Mã LT trên kênh xóa (xóa 30%)", "",
       f"Khối {BLOCK} byte, mỗi cỡ {TRIALS} lần, robust soliton c=0.1, delta=0.5.", "",
       "| k | Dữ liệu (KiB) | Số ký hiệu nhận / k (trung vị) | Thời gian giải (ms, trung vị) |", "|---|---|---|---|"]
for k in (32, 128, 512, 2048):
    runs = [trial(k, s) for s in range(1, TRIALS + 1)]
    out.append(f"| {k} | {k * BLOCK // 1024} | {statistics.median(r[0] for r in runs):.3f} | "
               f"{statistics.median(r[1] for r in runs) * 1000:.2f} |")
text = "\n".join(out) + "\n"
print(text)
Path("results").mkdir(exist_ok=True)
Path("results", "lt.md").write_text(text, encoding="utf-8")
