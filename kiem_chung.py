"""Kiểm lời giải MIP bằng vét cạn và kiểm Mệnh đề 4.1 trên bài toán mẫu."""
import itertools
from collections import Counter

from mp1 import ke_hoach_hien_tai, ncc_thay_doi, ton_trong_ong


def moi_ke_hoach(dl, kho, F, kich_ban):
    """Liệt kê mọi kế hoạch thoả (2), (3) của một kịch bản. Mỗi kế hoạch là (tần suất, [(tuyến, số lượt)])."""
    X0 = {r.S for r, _ in ke_hoach_hien_tai(kho)}
    ds = []
    lua_chon = [[dl.f0[i]] if kich_ban == "S2" else F[i] for i in dl.I]
    for bo_f in itertools.product(*lua_chon):
        tan_suat = dict(zip(dl.I, bo_f))
        ung_vien = [r for r in kho.values() if all(r.phi[i] == tan_suat[i] for i in r.S)]
        if kich_ban == "S1":
            ung_vien = [r for r in ung_vien if r.S in X0]
        if kich_ban == "S3-CFR":
            ung_vien = [r for r in ung_vien if len(set(r.phi.values())) == 1]

        def duyet(j, con_thieu, da_chon):
            """Duyệt đệ quy: với tuyến thứ j, thử mọi số lượt còn chở được, đến khi mọi NCC đủ lượt."""
            if all(v == 0 for v in con_thieu.values()):
                ds.append((tan_suat, list(da_chon)))
                return
            if j == len(ung_vien):
                return
            r = ung_vien[j]
            toi_da = min(con_thieu[i] for i in r.S)
            so_luot = [r.phi[r.S[0]]] if kich_ban == "S3-CFR" else range(1, toi_da + 1)
            for x in [0, *so_luot]:
                if x > toi_da:
                    continue
                con = dict(con_thieu)
                for i in r.S:
                    con[i] -= x
                duyet(j + 1, con, da_chon + ([(r, x)] if x else []))

        duyet(0, dict(tan_suat), [])
    return ds


def vet_can(dl, E, kho, ds, eps=0.0, B=None):
    """Kế hoạch rẻ nhất trong ds thoả (4) và ngân sách B."""
    kh0 = ke_hoach_hien_tai(kho)
    W0 = sum(ton_trong_ong(dl, E, i, dl.f0[i]) for i in dl.I)
    tot = None
    for tan_suat, ke_hoach in ds:
        if sum(ton_trong_ong(dl, E, i, tan_suat[i]) for i in dl.I) > (1 + eps) * W0 + 1e-9:
            continue
        if B is not None and len(ncc_thay_doi(ke_hoach, kh0)) > B:
            continue
        Z = sum(r.c * x for r, x in ke_hoach)
        if tot is None or Z < tot - 1e-9:
            tot = Z
    return tot


def kiem_menh_de_41(dl, kho, F):
    """Với mọi kế hoạch của S3: tập NCC mà (6)-(8) buộc z_i = 1 phải trùng tập thay đổi theo Định nghĩa 4.1.
    Trả về (số kế hoạch đã kiểm, số kế hoạch sai)."""
    kh0 = ke_hoach_hien_tai(kho)
    X0 = Counter()
    for r, x in kh0:
        X0[r.S] += x
    ds = moi_ke_hoach(dl, kho, F, "S3")
    sai = 0
    for _, ke_hoach in ds:
        X = Counter()
        for r, x in ke_hoach:
            X[r.S] += x
        bi_buoc = set()
        for S, x in X.items():
            if x and S not in X0:
                bi_buoc |= set(S)  # (6)
        for S, x0 in X0.items():
            if X[S] != x0:
                bi_buoc |= set(S)  # (7), (8)
        if bi_buoc != set(ncc_thay_doi(ke_hoach, kh0)):
            sai += 1
    return len(ds), sai
