"""Sinh kho tuyến ứng viên (Algorithm 3)."""
import itertools
from collections import Counter

from du_lieu import EPS


class Tuyen:
    """Tuyến r = (S, phi): tập NCC và nhãn tần suất của từng NCC. c là cước cả kỳ."""

    def __init__(self, S, phi, cac_ngay, hien_tai=False):
        """cac_ngay là kết quả E(r, d) của từng ngày; hien_tai đánh dấu tuyến của kế hoạch S0."""
        self.S = tuple(sorted(S))
        self.phi = dict(phi)
        self.cac_ngay = cac_ngay
        self.c = sum(e["cuoc"] for e in cac_ngay)
        self.hien_tai = hien_tai
        self.x0 = 0  # số lượt/ngày trong kế hoạch hiện tại

    @property
    def khoa(self):
        """Khoá duy nhất của tuyến: (tập NCC, nhãn tần suất theo thứ tự NCC)."""
        return self.S, tuple(self.phi[i] for i in self.S)

    def __repr__(self):
        """In tuyến dạng {A(2),B(1)}."""
        return "{" + ",".join(f"{i}({self.phi[i]})" for i in self.S) + "}"


def tan_suat_cho_phep(dl, E, f_max=4):
    """F_i: các tần suất mà NCC i đi riêng vẫn xếp vừa xe mọi ngày, luôn có tần suất hiện tại."""
    F = {}
    for i in dl.I:
        ok = {f for f in range(1, f_max + 1) if E.ca_ky((i,), {i: f}) is not None}
        F[i] = sorted(ok | {dl.f0[i]})
    return F


def lang_gieng(dl):
    """Hai NCC là láng giềng khi cùng vùng tuyến hoặc đang đi chung một chuyến."""
    N = {i: set() for i in dl.I}
    for a, b in itertools.permutations(dl.I, 2):
        if dl.vung[a] & dl.vung[b]:
            N[a].add(b)
    for ds in dl.chuyen_hien_tai.values():
        for a, b in itertools.permutations(ds, 2):
            N[a].add(b)
    return N


def tap_lien_thong(N, so_ncc_toi_da):
    """Mọi tập NCC liên thông trên đồ thị láng giềng, mở rộng dần từng NCC một."""
    tang = [{frozenset([i]) for i in N}]
    for _ in range(so_ncc_toi_da - 1):
        tang.append({S | {j} for S in tang[-1] for i in S for j in N[i] if j not in S})
    return set().union(*tang)


def quang_vong_them(dl, E, S):
    """Quãng đường tuyến trừ quãng đi riêng dài nhất của một NCC trong S."""
    km, _, _ = E.km_phut(E.thu_tu(S))
    xa_nhat = max(dl.km[dl.nha_may, dl.nut[i]] + dl.km[dl.nut[i], dl.nha_may] for i in S)
    return km - xa_nhat


def sinh_kho(dl, E, F, K_max, Delta, T_max):
    """Trả về kho tuyến {khoá: Tuyen} và số tập/tuyến bị loại theo từng bộ lọc."""
    kho = {}
    # tuyến hiện tại luôn có trong kho, không qua bộ lọc
    for ds in dl.chuyen_hien_tai.values():
        S = tuple(sorted(ds))
        phi = {i: dl.f0[i] for i in S}
        r = Tuyen(S, phi, E.ca_ky(S, phi, hien_tai=True), hien_tai=True)
        kho.setdefault(r.khoa, r).x0 += 1

    dem = Counter()
    # một điểm dừng có thể có nhiều NCC nên xét tập tới K_max + 2 NCC, rồi lọc theo số điểm dừng
    for S in sorted(tap_lien_thong(lang_gieng(dl), K_max + 2), key=lambda s: (len(s), sorted(s))):
        S = tuple(sorted(S))
        if E.km_phut(E.thu_tu(S))[2] > K_max:
            dem["K_max"] += 1
            continue
        if quang_vong_them(dl, E, S) > Delta + EPS:
            dem["Delta"] += 1
            continue
        for nhan in itertools.product(*(F[i] for i in S)):
            if (S, nhan) in kho:
                continue
            phi = dict(zip(S, nhan))
            cac_ngay = E.ca_ky(S, phi)
            if cac_ngay is None:
                dem["xep_san"] += 1
            elif max(e["phut"] for e in cac_ngay) > T_max + EPS:
                dem["T_max"] += 1
            else:
                kho[(S, nhan)] = Tuyen(S, phi, cac_ngay)
                dem["giu"] += 1
    return kho, dem
