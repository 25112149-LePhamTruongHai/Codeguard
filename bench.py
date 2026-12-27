"""R8: đo hiệu năng CRC-32, trung vị và khoảng tứ phân vị, trước/sau tối ưu.

Dùng: python bench.py
"""
import cProfile
import io
import platform
import pstats
import random
import statistics
import time
import zlib
from importlib import import_module
from importlib.metadata import version
from pathlib import Path

from codeguard.crc import CRC32

SIZE, REPEAT = 4 << 20, 15


def measure(f, data):
    f(data[:64])  # khởi động (Numba biên dịch ở lần gọi đầu)
    speeds = []
    for _ in range(REPEAT):
        start = time.perf_counter()
        f(data)
        speeds.append(len(data) / 1e6 / (time.perf_counter() - start))
    q1, median, q3 = statistics.quantiles(speeds, n=4)
    return median, q3 - q1


def run(size=SIZE):
    data = random.Random(8).randbytes(size)
    funcs = {"bảng tra byte (Python)": CRC32.table, "slicing-by-8 (Python)": CRC32.slicing8}
    try:
        from codeguard import fast
        funcs["bảng tra byte (Numba)"] = lambda d: fast.table(CRC32, d)
        funcs["slicing-by-8 (Numba)"] = lambda d: fast.slicing8(CRC32, d)
    except ImportError:
        print("Chưa cài numba: chỉ đo bản Python.")
    try:
        import crcmod.predefined
        try:
            import_module("crcmod._crcfunext")
            kind = "lõi C"
        except ImportError:
            kind = "thuần Python"
        funcs[f"crcmod ({kind})"] = crcmod.predefined.mkPredefinedCrcFun("crc-32")
    except ImportError:
        print("Chưa cài crcmod.")
    funcs["zlib.crc32"] = zlib.crc32

    result = {}
    for name, f in funcs.items():
        assert f(data) == zlib.crc32(data), name
        result[name] = measure(f, data)

    libs = []
    for lib in ("numba", "numpy", "crcmod"):
        try:
            libs.append(f"{lib} {version(lib)}")
        except Exception:
            pass
    out = ["# N2 / R8: hiệu năng CRC-32", "",
           f"Máy: {platform.processor() or platform.machine()}, {platform.system()}, "
           f"Python {platform.python_version()}, {', '.join(libs)}.",
           f"Dữ liệu {size / 2**20:g} MiB (seed 8), mỗi cài đặt lặp {REPEAT} lần.", "",
           "| Cài đặt | Trung vị (MB/s) | IQR | So với zlib |", "|---|---|---|---|"]
    out += [f"| {k} | {m:.1f} | {i:.1f} | {m / result['zlib.crc32'][0]:.4f} |" for k, (m, i) in result.items()]
    for kind in ("Python", "Numba"):
        a, b = f"slicing-by-8 ({kind})", f"bảng tra byte ({kind})"
        if a in result:
            out += ["", f"slicing-by-8 / bảng tra ({kind}): {result[a][0] / result[b][0]:.2f} lần (yêu cầu >= 2)."]
    fast_name = "slicing-by-8 (Numba)"
    other = next((k for k in result if k.startswith("crcmod")), None)
    if fast_name in result and other:
        out += ["", f"slicing-by-8 (Numba) / {other}: {result[fast_name][0] / result[other][0]:.2f} lần (yêu cầu >= 1)."]

    profile = cProfile.Profile()
    profile.runcall(CRC32.slicing8, data)
    text = io.StringIO()
    pstats.Stats(profile, stream=text).sort_stats("tottime").print_stats(4)
    rows = [line for line in text.getvalue().splitlines() if line.strip()]
    out += ["", "## Điểm nóng trước tối ưu (cProfile, bản Python)", "", "```", *rows, "```", "",
            "Gần như toàn bộ thời gian nằm trong vòng lặp của slicing8, nên vòng tối ưu là biên dịch "
            "vòng lặp này bằng Numba (codeguard/fast.py)."]
    return out


if __name__ == "__main__":
    text = "\n".join(run()) + "\n"
    print(text)
    Path("results").mkdir(exist_ok=True)
    Path("results", "n2_bench.md").write_text(text, encoding="utf-8")
