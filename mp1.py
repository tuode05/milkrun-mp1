"""Mô hình MP-1, ràng buộc (1)-(9), và các kịch bản S1, S2, S3, S3-CFR (Bảng 4.1)."""
from collections import Counter, defaultdict

import highspy
import numpy as np

KICH_BAN = ["S1", "S2", "S3", "S3-CFR"]


def ton_trong_ong(dl, E, i, f):
    """w_if (G6): thể tích gói lớn nhất mỗi ngày khi NCC i đi f lượt, lấy trung bình theo ngày."""
    tong = sum(max((dl.the_tich(i, g) for g in E.chia_goi(i, f, d)), default=0.0) for d in dl.ngay)
    return tong / len(dl.ngay)


def ke_hoach_hien_tai(kho):
    """Kế hoạch S0 dưới dạng [(tuyến, số lượt/ngày)]."""
    return [(r, r.x0) for r in kho.values() if r.hien_tai and r.x0]


def ncc_thay_doi(ke_hoach, ke_hoach_0):
    """Định nghĩa 4.1: i bị thay đổi khi có nhóm S chứa i mà X_S khác X_S^0."""
    X, X0 = Counter(), Counter()
    for r, x in ke_hoach:
        X[r.S] += x
    for r, x in ke_hoach_0:
        X0[r.S] += x
    return sorted({i for S in set(X) | set(X0) if X[S] != X0[S] for i in S})


def giai(dl, E, kho, F, kich_ban="S3", eps=0.0, B=None, gioi_han_giay=60):
    """Giải MP-1 bằng HiGHS. Trả về dict lời giải hoặc None nếu không khả thi."""
    X0 = Counter()
    for r, x in ke_hoach_hien_tai(kho):
        X0[r.S] += x

    R = list(kho.values())
    if kich_ban == "S1":
        R = [r for r in R if r.S in X0]
    if kich_ban == "S3-CFR":
        R = [r for r in R if len(set(r.phi.values())) == 1]
    if B is not None:
        # theo (6), nhóm mới chỉ chạy khi mọi NCC trong nhóm có z = 1, nên nhóm mới có tối đa B NCC
        R = [r for r in R if r.S in X0 or len(r.S) <= B]

    # S3-CFR: biến là u_r ∈ {0, 1} và x_r = f_r u_r, nên hệ số của biến trong (3) là f_r
    he_so = [r.phi[r.S[0]] if kich_ban == "S3-CFR" else 1 for r in R]

    # cột biến: x_r, rồi y_if, rồi z_i
    lb, ub, chi_phi = [], [], []
    for r, m in zip(R, he_so):
        lb.append(0)
        ub.append(1 if kich_ban == "S3-CFR" else highspy.kHighsInf)
        chi_phi.append(r.c * m)
    cap_if = [(i, f) for i in dl.I for f in F[i]]
    cot_y = {k: len(R) + j for j, k in enumerate(cap_if)}
    for i, f in cap_if:
        co_dinh = kich_ban == "S2"
        lb.append(1 if co_dinh and f == dl.f0[i] else 0)
        ub.append(0 if co_dinh and f != dl.f0[i] else 1)
        chi_phi.append(0)
    cot_z = {}
    if B is not None:
        for i in dl.I:
            cot_z[i] = len(lb)
            lb.append(0)
            ub.append(1)
            chi_phi.append(0)

    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(gioi_han_giay))
    h.setOptionValue("mip_rel_gap", 0.0)
    n = len(lb)
    h.addVars(n, np.array(lb, float), np.array(ub, float))
    h.changeColsCost(n, np.arange(n, dtype=np.int32), np.array(chi_phi, float))
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32),
                            np.array([highspy.HighsVarType.kInteger] * n))

    def them_rang_buoc(duoi, tren, cot, he):
        """Thêm ràng buộc duoi <= tổng he[k] * biến cot[k] <= tren."""
        h.addRow(duoi, tren, len(cot), np.array(cot, np.int32), np.array(he, float))

    inf = highspy.kHighsInf

    # (2) mỗi NCC chọn đúng một tần suất
    for i in dl.I:
        them_rang_buoc(1, 1, [cot_y[(i, f)] for f in F[i]], [1] * len(F[i]))

    # (3) GFR: tổng lượt của các tuyến chở i với nhãn f bằng f nếu i chọn f, bằng 0 nếu không
    tuyen_co = defaultdict(list)
    for j, r in enumerate(R):
        for i in r.S:
            tuyen_co[(i, r.phi[i])].append(j)
    for i, f in cap_if:
        cot = tuyen_co[(i, f)]
        them_rang_buoc(0, 0, cot + [cot_y[(i, f)]], [he_so[j] for j in cot] + [-f])

    # (4) tồn trong ống không vượt (1 + ε) W0
    w = {k: ton_trong_ong(dl, E, *k) for k in cap_if}
    W0 = sum(w[(i, dl.f0[i])] for i in dl.I)
    them_rang_buoc(-inf, (1 + eps) * W0, [cot_y[k] for k in cap_if], [w[k] for k in cap_if])

    # (6)-(9) ngân sách thay đổi
    if B is not None:
        f_max = {i: max(F[i]) for i in dl.I}
        for i in dl.I:  # (6) NCC không được đổi thì không đi nhóm mới
            cot = [j for j, r in enumerate(R) if i in r.S and r.S not in X0]
            them_rang_buoc(-inf, 0, cot + [cot_z[i]], [he_so[j] for j in cot] + [-f_max[i]])
        nhom_moi = defaultdict(list)
        for j, r in enumerate(R):
            if r.S not in X0:
                nhom_moi[r.S].append(j)
        for S, cot in nhom_moi.items():  # dạng chặt hơn của (6): X_S <= U_S z_i
            U = min(f_max[i] for i in S)
            for i in S:
                them_rang_buoc(-inf, 0, cot + [cot_z[i]], [he_so[j] for j in cot] + [-U])
        for S, x0 in X0.items():  # (7), (8) nhóm cũ giữ X_S = X_S^0 khi z_i = 0
            cot = [j for j, r in enumerate(R) if r.S == S]
            U = min(f_max[i] for i in S)
            for i in S:
                them_rang_buoc(-inf, x0, cot + [cot_z[i]], [he_so[j] for j in cot] + [-(U - x0)])
                them_rang_buoc(-inf, -x0, cot + [cot_z[i]], [-he_so[j] for j in cot] + [-x0])
        them_rang_buoc(-inf, B, [cot_z[i] for i in dl.I], [1] * len(dl.I))  # (9)

    # khởi đầu bằng kế hoạch hiện tại, khả thi với S1, S2, S3 khi ε >= 0
    if kich_ban in ("S1", "S2", "S3") and eps >= 0:
        x = np.zeros(n)
        for j, r in enumerate(R):
            x[j] = r.x0 if r.hien_tai else 0
        for i, f in cap_if:
            x[cot_y[(i, f)]] = 1 if f == dl.f0[i] else 0
        loi_giai = highspy.HighsSolution()
        loi_giai.col_value = list(x)
        h.setSolution(loi_giai)

    h.run()
    if h.getInfo().primal_solution_status == 0:
        return None
    val = h.getSolution().col_value
    ke_hoach = [(R[j], int(round(val[j] * he_so[j]))) for j in range(len(R)) if val[j] > 0.5]
    tan_suat = {i: f for i, f in cap_if if val[cot_y[(i, f)]] > 0.5}
    return {"Z": sum(r.c * x for r, x in ke_hoach),
            "ke_hoach": ke_hoach,
            "tan_suat": tan_suat,
            "W/W0": sum(w[(i, tan_suat[i])] for i in dl.I) / W0}
