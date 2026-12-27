# N2 / R8: hiệu năng CRC-32

Máy: Intel64 Family 6 Model 154 Stepping 4, GenuineIntel, Windows, Python 3.14.4, numba 0.68.1, numpy 2.5.5, crcmod 1.7.
Dữ liệu 4 MiB (seed 8), mỗi cài đặt lặp 15 lần.

| Cài đặt | Trung vị (MB/s) | IQR | So với zlib |
|---|---|---|---|
| bảng tra byte (Python) | 8.6 | 0.2 | 0.0005 |
| slicing-by-8 (Python) | 11.6 | 0.5 | 0.0007 |
| bảng tra byte (Numba) | 647.9 | 210.9 | 0.0383 |
| slicing-by-8 (Numba) | 2311.2 | 61.7 | 0.1367 |
| crcmod (thuần Python) | 13.9 | 0.2 | 0.0008 |
| zlib.crc32 | 16912.5 | 784.4 | 1.0000 |

slicing-by-8 / bảng tra (Python): 1.34 lần (yêu cầu >= 2).

slicing-by-8 / bảng tra (Numba): 3.57 lần (yêu cầu >= 2).

slicing-by-8 (Numba) / crcmod (thuần Python): 166.59 lần (yêu cầu >= 1).

## Điểm nóng trước tối ưu (cProfile, bản Python)

```
         524295 function calls in 0.468 seconds
   Ordered by: internal time
   List reduced from 7 to 4 due to restriction <4>
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    0.409    0.409    0.468    0.468 C:\Users\Admin\Downloads\Codeguard-1.0\codeguard\crc.py:86(slicing8)
   524288    0.054    0.000    0.054    0.000 {built-in method from_bytes}
        1    0.005    0.005    0.005    0.005 {method 'translate' of 'bytes' objects}
        1    0.000    0.000    0.000    0.000 {method 'disable' of '_lsprof.Profiler' objects}
```

Gần như toàn bộ thời gian nằm trong vòng lặp của slicing8, nên vòng tối ưu là biên dịch vòng lặp này bằng Numba (codeguard/fast.py).
