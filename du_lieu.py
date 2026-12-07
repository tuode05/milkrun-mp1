"""Đọc dữ liệu đầu vào từ các file CSV trong một thư mục."""
import csv
import math
import os
from collections import Counter, defaultdict

EPS = 1e-9


def doc_bang(thu_muc, ten):
    """Đọc một file CSV thành danh sách dòng (dict theo tên cột)."""
    with open(os.path.join(thu_muc, ten + ".csv"), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def doc_ma_tran(thu_muc, ten):
    """Đọc ma trận khoảng cách hoặc thời gian thành dict (từ, đến) -> giá trị."""
    with open(os.path.join(thu_muc, ten + ".csv"), encoding="utf-8-sig") as f:
        dong = list(csv.reader(f))
    cot = dong[0][1:]
    return {(r[0], cot[j]): float(r[j + 1]) for r in dong[1:] for j in range(len(cot))}


class DuLieu:
    """Toàn bộ dữ liệu đầu vào của bài toán, đọc từ một thư mục CSV."""

    def __init__(self, thu_muc):
        """Đọc lần lượt: NCC, ngày, tham số, kiện, nhu cầu, xe, cước, quy tắc chồng, ma trận, kế hoạch hiện tại."""
        ncc = {r["ma_ncc"]: r for r in doc_bang(thu_muc, "ncc")}
        self.I = sorted(ncc)
        self.nut = {i: ncc[i]["ma_nut"] for i in self.I}
        self.f0 = {i: int(ncc[i]["tan_suat_hien_tai"]) for i in self.I}
        self.vung = {i: set(ncc[i]["route_hien_tai"].split(",")) for i in self.I}
        self.ngay = [int(r["d"]) for r in doc_bang(thu_muc, "lich")]

        tham_so = {r["ten"]: r["gia_tri"] for r in doc_bang(thu_muc, "tham_so")}
        self.nha_may = tham_so["Mã nút nhà máy"]

        # kích thước kiện: (dài, rộng, cao) với dài >= rộng
        self.kich_thuoc = {}
        for r in doc_bang(thu_muc, "bao_bi"):
            a, b, c = float(r["dai_m"]), float(r["rong_m"]), float(r["cao_m"])
            self.kich_thuoc[(r["ma_ncc"], r["loai_bao_bi"])] = (max(a, b), min(a, b), c)

        # nhu cầu q[(i, d)] = {loại kiện: số kiện}
        self.q = defaultdict(Counter)
        for r in doc_bang(thu_muc, "nhu_cau"):
            self.q[(r["ma_ncc"], int(r["d"]))][r["loai_bao_bi"]] += int(r["so_kien"])

        # xe xếp theo chiều dài sàn tăng dần; mọi xe cùng rộng và cao
        self.xe = sorted(((r["loai_xe"], float(r["dai_m"]), float(r["rong_m"]), float(r["cao_m"]))
                          for r in doc_bang(thu_muc, "xe")), key=lambda x: x[1])
        self.rong = self.xe[0][2]
        self.cao = self.xe[0][3]

        self.bac_gia = defaultdict(list)
        self.phi_dung = {}
        for r in doc_bang(thu_muc, "cuoc"):
            km_den = float(r["km_den"]) if r["km_den"] else math.inf
            self.bac_gia[r["loai_xe"]].append((float(r["km_tren"]), km_den, float(r["don_gia"])))
            self.phi_dung[r["loai_xe"]] = float(r["phi_diem_dung"] or 0)

        self.chong = {(r["kien_duoi"], r["kien_tren"]): r["cho_phep"] == "1"
                      for r in doc_bang(thu_muc, "chong_hang")}
        self.phut_xep_do = {r["loai_bao_bi"]: float(r["phut_moi_kien"]) for r in doc_bang(thu_muc, "xep_do")}
        self.km = doc_ma_tran(thu_muc, "khoang_cach_km")
        self.phut = doc_ma_tran(thu_muc, "thoi_gian_phut")

        # kế hoạch hiện tại: mỗi mã chuyến là một lượt, gồm các NCC đi chung
        self.chuyen_hien_tai = defaultdict(list)
        for r in doc_bang(thu_muc, "chuyen_hien_tai"):
            self.chuyen_hien_tai[r["ma_chuyen"]].append(r["ma_ncc"])

    def don_gia(self, xe, km):
        """Đơn giá theo km của xe, lấy theo bậc chứa tổng quãng đường chuyến."""
        for tu, den, gia in self.bac_gia[xe]:
            if tu < km <= den or (km == 0 and tu == 0):
                return gia
        raise ValueError(f"không có bậc giá cho {xe}, {km} km")

    def cuoc(self, xe, km, so_diem):
        """Công thức (10)."""
        return self.don_gia(xe, km) * km + self.phi_dung[xe] * so_diem

    def the_tich(self, i, dem):
        """Tổng thể tích của một gói hàng của NCC i."""
        return sum(n * math.prod(self.kich_thuoc[(i, k)]) for k, n in dem)
