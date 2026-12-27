"""Thực nghiệm N1-N3.  Dùng: python experiments.py [n1|n2|n3|all] [--quick]

Kết quả được in ra và lưu vào thư mục results/.
"""
import argparse
import importlib
import os
import platform
import random
import string
import time
import timeit
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from codeguard import checkdigit as cd, hamming, qr, rs
from codeguard._tables import QR_BLOCKS
from codeguard.crc import CRC, CRC32

DIGITS, UPPER = string.digits, string.ascii_uppercase


def save(name, lines):
    text = "\n".join(lines) + "\n"
    print(text)
    Path("results").mkdir(exist_ok=True)
    Path("results", name + ".md").write_text(text, encoding="utf-8")


def rand(chars, n):
    return "".join(random.choices(chars, k=n))


def with_check(n, check, chars=DIGITS, prefix=""):
    def make():
        body = prefix + rand(chars, n)
        return body + check(body)
    return make


def iban():
    bban = rand(UPPER, 4) + rand(DIGITS, 14)
    return "GB" + cd.iban_check("GB", bban) + bban


def n1(quick):
    schemes = {
        "ISBN-10": (with_check(9, cd.isbn10_check), cd.isbn10_valid),
        "ISBN-13": (with_check(9, cd.isbn13_check, prefix="978"), cd.isbn13_valid),
        "EAN-13": (with_check(12, cd.ean13_check), cd.ean13_valid),
        "Luhn (16 số)": (with_check(15, cd.luhn_check), cd.luhn_valid),
        "IBAN (GB)": (iban, cd.iban_valid),
        "Verhoeff (12 số)": (with_check(11, cd.verhoeff_check), cd.verhoeff_valid),
        "ISSN": (with_check(7, cd.issn_check), cd.issn_valid),
    }
    words = 200 if quick else 3000
    out = [f"# N1: mã định danh ({words} từ mã ngẫu nhiên mỗi hệ)",
           "Với mỗi từ mã, thử mọi lỗi thay một ký tự (cùng loại chữ/số) và mọi lỗi đổi chỗ kề nhau.", "",
           "| Hệ mã | Lỗi đơn: phát hiện/thử | Đổi chỗ: phát hiện/thử | Cặp bị lọt |",
           "|---|---|---|---|"]
    for name, (make, valid) in schemes.items():
        random.seed(1)
        s_all = s_hit = t_all = t_hit = 0
        missed = set()
        for _ in range(words):
            c = make()
            assert valid(c)
            for i, old in enumerate(c):
                for new in (DIGITS if old in DIGITS else UPPER):
                    if new != old:
                        s_all += 1
                        s_hit += not valid(c[:i] + new + c[i + 1:])
            for i in range(len(c) - 1):
                a, b = c[i], c[i + 1]
                if a != b:
                    t_all += 1
                    if valid(c[:i] + b + a + c[i + 2:]):
                        missed.add("".join(sorted(a + b)))
                    else:
                        t_hit += 1
        out.append(f"| {name} | {s_hit}/{s_all} ({s_hit / s_all:.4%}) | "
                   f"{t_hit}/{t_all} ({t_hit / t_all:.4%}) | {', '.join(sorted(missed)) or 'không'} |")

    out += ["", "## Hamming (vét cạn cả 16 từ mã)", "",
            "| Mã | 1 lỗi: sửa đúng | 2 lỗi: báo phát hiện |", "|---|---|---|"]
    for ext, n in ((False, 7), (True, 8)):
        one = two = two_hit = 0
        for d in range(16):
            w = hamming.encode(d, ext)
            for i in range(n):
                one += hamming.decode(w ^ 1 << i, ext)[0] == d
                for j in range(i + 1, n):
                    two += 1
                    try:
                        hamming.decode(w ^ 1 << i ^ 1 << j, ext)
                    except ValueError:
                        two_hit += 1
        out.append(f"| ({n},4) | {one}/{16 * n} | {two_hit}/{two} |")
    out += ["", "Bộ giải mã (7,4) ở chế độ sửa lỗi nên 2 lỗi bị sửa nhầm; "
            "nếu chỉ kiểm tra hội chứng khác 0 (chế độ phát hiện) thì mới phát hiện được 2 lỗi."]
    save("n1", out)


def n2(quick):
    total = 10**4 if quick else 10**6
    random.seed(2)
    bad_table = bad_slice = 0
    for _ in range(total):
        data = random.randbytes(random.randrange(65))
        ref = zlib.crc32(data)
        bad_table += CRC32.table(data) != ref
        bad_slice += CRC32.slicing8(data) != ref
    out = ["# N2: CRC", f"Máy: {platform.processor() or platform.machine()}, Python {platform.python_version()}", "",
           f"So với zlib.crc32 trên {total} chuỗi (0-64 byte): bảng tra lệch {bad_table}, slicing-by-8 lệch {bad_slice}.", ""]

    try:
        from crccheck import crc as cc
        ok = n = 0
        for m in cc.ALLCRCCLASSES:
            model = CRC(m._width, m._poly, m._initvalue, m._reflect_input, m._reflect_output, m._xor_output)
            if m._width <= 64 and m._check_result is not None:
                n += 1
                ok += all(f(b"123456789") == m._check_result
                          for f in (model.bitwise, model.table, model.slicing8))
        out += [f"Giá trị kiểm tra của 123456789 (tham số lấy từ gói crccheck): khớp {ok}/{n} mô hình.", ""]
    except ImportError:
        out += ["Chưa cài crccheck: bỏ qua phần các mô hình RevEng.", ""]

    data = os.urandom(1 << (18 if quick else 22))
    funcs = {"bảng tra byte": CRC32.table, "slicing-by-8": CRC32.slicing8, "zlib.crc32": zlib.crc32}
    try:
        import crcmod.predefined
        try:
            importlib.import_module("crcmod._crcfunext")
            label = "crcmod (lõi C)"
        except ImportError:
            label = "crcmod (thuần Python)"
        funcs[label] = crcmod.predefined.mkPredefinedCrcFun("crc-32")
    except ImportError:
        out += ["Chưa cài crcmod: bỏ qua so sánh.", ""]
    speed = {}
    for name, f in funcs.items():
        assert f(data) == zlib.crc32(data)
        speed[name] = len(data) / 1e6 / min(timeit.repeat(lambda: f(data), number=1, repeat=3))
    out += ["| Cài đặt | MB/s | So với zlib |", "|---|---|---|"]
    out += [f"| {k} | {v:.1f} | {v / speed['zlib.crc32']:.4f} |" for k, v in speed.items()]
    out += ["", f"slicing-by-8 / bảng tra = {speed['slicing-by-8'] / speed['bảng tra byte']:.2f} lần (đề yêu cầu >= 2)."]
    save("n2", out)


def rs_trial(seed):
    """Một từ mã RS(255,223) với t lỗi, f xóa, 2t + f <= 32."""
    import reedsolo
    r = random.Random(seed)
    data = r.randbytes(223)
    word = rs.encode(data, 32)
    f = r.randint(0, 32)
    t = r.randint(0, (32 - f) // 2)
    pos = r.sample(range(255), t + f)
    bad = bytearray(word)
    for i in pos:
        bad[i] ^= r.randrange(1, 256)
    erased = pos[t:]
    try:
        ours = rs.decode(bytes(bad), 32, erased)
    except rs.RSError:
        ours = None
    codec = reedsolo.RSCodec(32)
    try:
        theirs = bytes(codec.decode(bytearray(bad), erase_pos=erased)[0])
    except reedsolo.ReedSolomonError:
        theirs = None
    return ours == data, ours == theirs, bytes(codec.encode(data)) == word


def qr_check():
    from segno import consts, encoder
    levels = {"L": consts.ERROR_LEVEL_L, "M": consts.ERROR_LEVEL_M,
              "Q": consts.ERROR_LEVEL_Q, "H": consts.ERROR_LEVEL_H}
    r = random.Random(4)
    same = 0
    for (version, level), spec in QR_BLOCKS.items():
        data = r.randbytes(sum(c * k for c, _, k in spec))
        buff = encoder.Buffer()
        for byte in data:
            buff.append_bits(byte, 8)
        bits = "".join(map(str, encoder.make_final_message(version, levels[level], buff)))
        ours = qr.final_codewords(data, version, level)
        same += ours == bytes(int(bits[i:i + 8], 2) for i in range(0, len(ours) * 8, 8))
    return same, len(QR_BLOCKS)


def n3(quick):
    total = 500 if quick else 10**5
    start, fixed, same, enc = time.time(), 0, 0, 0
    with ProcessPoolExecutor() as pool:
        for i, (a, b, c) in enumerate(pool.map(rs_trial, range(total), chunksize=50), 1):
            fixed, same, enc = fixed + a, same + b, enc + c
            if i % 5000 == 0:
                print(f"  {i}/{total} ({time.time() - start:.0f} giây)", flush=True)
    q, qn = qr_check()
    save("n3", ["# N3: Reed-Solomon", "",
                f"RS(255,223), {total} từ mã, số lỗi và xóa ngẫu nhiên với 2t + f <= 32.", "",
                "| Tiêu chí | Kết quả |", "|---|---|",
                f"| Sửa đúng | {fixed}/{total} |",
                f"| Kết quả giải mã trùng reedsolo | {same}/{total} |",
                f"| Kết quả mã hóa trùng reedsolo | {enc}/{total} |",
                f"| Chuỗi byte QR trùng segno (40 phiên bản x 4 mức) | {q}/{qn} |",
                "", f"Thời gian chạy: {time.time() - start:.0f} giây."])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("which", nargs="?", default="all", choices=["n1", "n2", "n3", "all"])
    p.add_argument("--quick", action="store_true", help="chạy mẫu nhỏ để thử")
    a = p.parse_args()
    for name, fn in (("n1", n1), ("n2", n2), ("n3", n3)):
        if a.which in (name, "all"):
            fn(a.quick)
