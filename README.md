# CodeGuard

Thư viện Python và API web để sinh, kiểm tra và sửa lỗi dữ liệu. Đề tài 09, học phần Toán rời rạc.

## Chức năng

| Yêu cầu | Nội dung | File |
|---|---|---|
| F1 | ISBN-10, ISBN-13, EAN-13, Luhn, IBAN, Verhoeff, ISSN | `codeguard/checkdigit.py` |
| F2 | Hamming (7,4) và (8,4) | `codeguard/hamming.py` |
| F3 | CRC tham số hóa: theo bit, bảng tra, slicing-by-8, ghép khối | `codeguard/crc.py`, `codeguard/fast.py` |
| F4 | Reed–Solomon sửa lỗi và xóa, khối sửa lỗi QR | `codeguard/rs.py`, `codeguard/qr.py` |
| F5 | API web, trang mô phỏng lỗi, tài liệu, đóng gói | `codeguard/api.py`, `codeguard/static/`, `docs/`, `pyproject.toml` |
| Mở rộng | Mã đài phun LT cho kênh xóa | `codeguard/lt.py` |

## Cài đặt

```
py -m venv .venv
.venv\Scripts\python -m pip install -e ".[web,dev,fast]"
```


## Chạy trang demo

```
.venv\Scripts\python -m uvicorn codeguard.api:app
```

Mở http://127.0.0.1:8000 (tài liệu API ở `/docs`). Bấm `Ctrl+C` để tắt.

## Dùng thư viện

```python
from codeguard import checkdigit, hamming, rs
from codeguard.crc import CRC32

checkdigit.isbn10_valid("0-306-40615-2")   
hamming.decode(hamming.encode(11) ^ 4)     
CRC32.table(b"123456789")                  
rs.decode(rs.encode(b"xin chao", 10), 10)  
```

## Kiểm thử

```
.venv\Scripts\python -m pytest --cov=codeguard --cov-branch
.venv\Scripts\python -m mypy
.venv\Scripts\python mutate.py hamming
```

GitHub Actions (`.github/workflows/ci.yml`) chạy mypy, kiểm thử, đo độ phủ và kiểm tra tệp Lean.

## Thực nghiệm

```
.venv\Scripts\python experiments.py all
.venv\Scripts\python bench.py
.venv\Scripts\python lt_experiment.py
```

| Lệnh | Nội dung | Kết quả |
|---|---|---|
| `experiments.py` | N1–N3: phát hiện lỗi, CRC, Reed–Solomon | `results/n1.md` – `n3.md` |
| `bench.py` | Hiệu năng CRC-32 trước và sau tối ưu | `results/n2_bench.md` |
| `lt_experiment.py` | Chi phí giải mã LT | `results/lt.md` |

Độ phủ kiểm thử (N4) lưu ở `results/n4.md`.

## Chứng minh hình thức

`lean/ISBN10.lean` chứng minh ISBN-10 phát hiện mọi lỗi sai một chữ số và đổi chỗ hai chữ số kề. Cần Lean 4.15.0:

```
lean lean/ISBN10.lean
```

## Tài liệu và dữ liệu

- Tài liệu thư viện: `.venv\Scripts\python -m pdoc codeguard -o docs`, mở `docs/index.html`.
- Nguồn dữ liệu và giấy phép: `DATA.md`.
- Phiên bản phụ thuộc: `requirements.txt`.

## Giới hạn

- Chữ số kiểm tra và CRC chỉ phát hiện lỗi ngẫu nhiên, không chống giả mạo.
- IBAN chưa kiểm tra cấu trúc chi tiết của BBAN.
- Module QR sinh chuỗi byte, chưa vẽ mã QR.
- Tốc độ CRC đạt yêu cầu ở bản Numba; bản Python thuần chậm hơn nhiều.
