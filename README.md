# Lập kế hoạch milk-run theo nguyên tắc tần suất tổng quát (MP-1)

Mã nguồn đi kèm đồ án thiết kế "Lập kế hoạch milk-run tháng đồng thời chọn tần suất, gom tuyến và loại xe tại một nhà máy lắp ráp ô tô" (Hoàng Minh Tú, Lê Nam Phong, Trường Đại học Bách khoa – ĐHQG-HCM, 2026).
Mô hình chọn đồng thời nhóm nhà cung cấp, tần suất thu gom và loại xe, có giới hạn tồn kho và giới hạn số nhà cung cấp phải thay đổi kế hoạch.

Dữ liệu trong `du_lieu_mau/` là bộ số giả lập 4 nhà cung cấp, 3 ngày, dùng trong mục 4.9 và Chương 5. Không có dữ liệu của doanh nghiệp.

## Cấu trúc

| File | Nội dung | Mục trong đồ án |
|---|---|---|
| `du_lieu.py` | Đọc dữ liệu CSV, công thức cước (10) | 4.4.2, 4.9.1 |
| `danh_gia.py` | Hàm đánh giá tuyến E(r, d) và thuật toán xếp sàn | 4.4, Algorithm 1 và 2 |
| `kho_tuyen.py` | Sinh kho tuyến ứng viên và các bộ lọc | 4.5, Algorithm 3 |
| `mp1.py` | Mô hình MP-1, ràng buộc (1)–(9), các kịch bản | 4.3, 4.6, Bảng 4.1 |
| `kiem_chung.py` | Vét cạn để kiểm MIP, kiểm Mệnh đề 4.1 | 4.9.4, Phụ lục B |
| `chay.py` | Chạy thí nghiệm E1–E4, ghi `ket_qua.json` | Chương 5 |

Thứ tự đọc gợi ý: `danh_gia.py` → `kho_tuyen.py` → `mp1.py` → `chay.py`.

## Chạy

Cần Python 3.10 trở lên.

```
pip install -r requirements.txt
python chay.py
```

Khoảng một phút. Kết quả cần ra:

```
Kho tuyến: 362 tuyến
S0 (kế hoạch hiện tại): 4488
E1: S1 4488, S2 3630, S3 3582, S3-CFR 4080
Mệnh đề 4.1: 75182 kế hoạch, 0 sai
MIP khớp vét cạn: 30/30
```

## Dữ liệu đầu vào (`du_lieu_mau/`)

| File | Nội dung |
|---|---|
| `ncc.csv` | Nhà cung cấp, điểm dừng, tần suất hiện tại |
| `nhu_cau.csv` | Số kiện mỗi loại theo ngày |
| `bao_bi.csv` | Kích thước kiện |
| `xe.csv`, `cuoc.csv` | Kích thước sàn xe, bậc đơn giá, phí điểm dừng |
| `chong_hang.csv` | Loại kiện nào được đặt lên loại nào |
| `khoang_cach_km.csv`, `thoi_gian_phut.csv` | Ma trận khoảng cách và thời gian |
| `chuyen_hien_tai.csv` | Kế hoạch hiện tại (S0) |
| `lich.csv`, `xep_do.csv`, `tham_so.csv` | Ngày trong kỳ, thời gian xếp dỡ, tham số |
