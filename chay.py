"""Chạy toàn bộ thí nghiệm E1-E4 trên bài toán mẫu, so MIP với vét cạn và ghi kết quả ra ket_qua.json.

Cách chạy:  python chay.py
"""
import json
import time

from danh_gia import DanhGia
from du_lieu import DuLieu
from kho_tuyen import sinh_kho, tan_suat_cho_phep
from kiem_chung import kiem_menh_de_41, moi_ke_hoach, vet_can
from mp1 import KICH_BAN, giai, ke_hoach_hien_tai, ncc_thay_doi

THU_MUC = "du_lieu_mau"
CAC_EPS = [-0.10, -0.05, 0.0, 0.05, 0.10]


class BaiToan:
    """Một bài toán đã dựng sẵn: dữ liệu, hàm đánh giá, tập tần suất, kho tuyến và kế hoạch hiện tại."""

    def __init__(self, thu_muc=THU_MUC, K_max=3, Delta=30, T_max=300, chong_hang=True):
        """Dựng bài toán với bộ tham số lọc; chong_hang=False dùng cho thí nghiệm E4."""
        self.dl = DuLieu(thu_muc)
        if not chong_hang:
            self.dl.chong = {k: False for k in self.dl.chong}
        self.E = DanhGia(self.dl)
        self.F = tan_suat_cho_phep(self.dl, self.E)
        self.kho, self.loai = sinh_kho(self.dl, self.E, self.F, K_max, Delta, T_max)
        self.kh0 = ke_hoach_hien_tai(self.kho)
        self.Z0 = sum(r.c * x for r, x in self.kh0)

    def giai(self, kich_ban="S3", eps=0.0, B=None):
        """Giải MP-1 cho một kịch bản, một mức ε và một ngân sách B."""
        return giai(self.dl, self.E, self.kho, self.F, kich_ban, eps, B)

    def mo_ta(self, kq):
        """Rút lời giải về dạng dễ đọc: cước, tần suất, các tuyến, tỉ lệ tồn và NCC bị thay đổi."""
        if kq is None:
            return None
        return {"Z": round(kq["Z"], 2),
                "tan_suat": "".join(str(kq["tan_suat"][i]) for i in self.dl.I),
                "tuyen": [f"{r}×{x}" for r, x in sorted(kq["ke_hoach"], key=lambda t: t[0].S)],
                "W/W0": round(kq["W/W0"], 4),
                "ncc_doi": "".join(ncc_thay_doi(kq["ke_hoach"], self.kh0))}


def main():
    """Chạy E1-E4, so từng lời giải MIP với vét cạn, in tóm tắt và ghi ket_qua.json."""
    bat_dau = time.time()
    bt = BaiToan()
    print(f"Kho tuyến: {len(bt.kho)} tuyến, loại: {dict(bt.loai)}")
    print(f"S0 (kế hoạch hiện tại): {bt.Z0:.0f}")

    ds = {kb: moi_ke_hoach(bt.dl, bt.kho, bt.F, kb) for kb in KICH_BAN}
    kiem = []

    def giai_va_kiem(kb, eps=0.0, B=None):
        """Giải bằng MIP, giải lại bằng vét cạn và ghi lại hai kết quả có khớp không."""
        kq = bt.giai(kb, eps, B)
        z_mip = None if kq is None else kq["Z"]
        z_vc = vet_can(bt.dl, bt.E, bt.kho, ds[kb], eps, B)
        khop = (z_mip is None and z_vc is None) or (z_mip is not None and z_vc is not None and abs(z_mip - z_vc) < 1e-6)
        if not any(k["kich_ban"] == kb and k["eps"] == eps and k["B"] == B for k in kiem):
            kiem.append({"kich_ban": kb, "eps": eps, "B": B, "MIP": z_mip, "vet_can": z_vc, "khop": khop})
        return bt.mo_ta(kq)

    kq = {"kho": len(bt.kho), "loai": dict(bt.loai), "S0": bt.Z0}
    kq["E1"] = {kb: giai_va_kiem(kb) for kb in KICH_BAN}
    kq["E2"] = {kb: {e: giai_va_kiem(kb, e) for e in CAC_EPS} for kb in ("S3", "S3-CFR", "S1", "S2")}
    kq["E3"] = {e: {B: giai_va_kiem("S3", e, B) for B in range(5)} for e in (0.0, 0.05)}
    so_kh, sai = kiem_menh_de_41(bt.dl, bt.kho, bt.F)
    kq["menh_de_41"] = {"so_ke_hoach": so_kh, "sai": sai}
    kq["kiem_mip"] = kiem

    kq["E4"] = {}
    for ten, tham_so in [("Không chồng hàng", {"chong_hang": False}), ("K_max = 2", {"K_max": 2}),
                         ("Δ = 15 km", {"Delta": 15}), ("Δ = 10 km", {"Delta": 10})]:
        b = BaiToan(**tham_so)
        kq["E4"][ten] = {"kho": len(b.kho), "S0": b.Z0, "S3": b.mo_ta(b.giai("S3"))}

    json.dump(kq, open("ket_qua.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("E1:", {kb: v["Z"] for kb, v in kq["E1"].items()})
    print("E2 S3:", {e: v and v["Z"] for e, v in kq["E2"]["S3"].items()})
    print("E2 S3-CFR:", {e: v and v["Z"] for e, v in kq["E2"]["S3-CFR"].items()})
    print("E3 (ε = 0):", {B: (v["Z"], v["ncc_doi"]) for B, v in kq["E3"][0.0].items() if v})
    print("E4:", {k: (v["kho"], v["S0"], v["S3"]["Z"]) for k, v in kq["E4"].items()})
    print(f"Mệnh đề 4.1: {so_kh} kế hoạch, {sai} sai")
    print(f"MIP khớp vét cạn: {sum(k['khop'] for k in kiem)}/{len(kiem)}")
    print(f"Thời gian: {time.time() - bat_dau:.1f} giây")


if __name__ == "__main__":
    main()
