"""Hàm đánh giá tuyến E(r, d) (Algorithm 1) và thuật toán xếp sàn (Algorithm 2)."""
import itertools
import math
from collections import Counter

import networkx as nx

from du_lieu import EPS


def loai_goc(k):
    """Loại kiện gốc (Pallet, Module, Dolly), bỏ phần ghi cỡ khung."""
    # dữ liệu thật ghi kèm cỡ khung sau dấu |, ví dụ "Dolly|1800x1100x1300"
    return k.split("|")[0]


class XepSan:
    """Algorithm 2: xếp các lượt hàng của một chuyến lên sàn xe, trả về chiều dài sàn cần dùng L_req."""

    def __init__(self, dl):
        """Hai bộ nhớ đệm: cột đã chồng của từng NCC và kết quả xếp của từng chuyến."""
        self.dl = dl
        self._cot = {}
        self._kq = {}

    def chong_duoc(self, i, duoi, tren):
        """Kiện tren có đặt được lên kiện duoi không: theo bảng chồng hàng, chiều cao thùng và đáy kiện."""
        dl = self.dl
        if not dl.chong.get((loai_goc(duoi), loai_goc(tren)), False):
            return False
        Ld, Wd, Hd = dl.kich_thuoc[(i, duoi)]
        Lt, Wt, Ht = dl.kich_thuoc[(i, tren)]
        if Hd + Ht > dl.cao + EPS:
            return False
        if loai_goc(duoi) == "Pallet":
            return Lt <= Ld + EPS and Wt <= Wd + EPS
        return abs(Lt - Ld) < EPS and abs(Wt - Wd) < EPS

    def chong_cot(self, i, dem):
        """Bước 2: chồng kiện của NCC i thành cột tối đa hai tầng.

        Mỗi kiện là một đỉnh, hai kiện chồng được thì nối cạnh, trọng số là diện tích đáy kiện trên.
        Ghép cặp nhiều cặp nhất, hoà thì tổng trọng số lớn nhất (Edmonds), nên sàn bị chiếm nhỏ nhất.
        Trả về danh sách cột (đáy cột, các kiện từ dưới lên).
        """
        khoa = (i, dem)
        if khoa in self._cot:
            return self._cot[khoa]
        dl = self.dl
        kien = [k for k, n in dem for _ in range(n)]
        G = nx.Graph()
        G.add_nodes_from(range(len(kien)))
        kien_duoi = {}
        for a, b in itertools.combinations(range(len(kien)), 2):
            if self.chong_duoc(i, kien[a], kien[b]):
                d, t = a, b
            elif self.chong_duoc(i, kien[b], kien[a]):
                d, t = b, a
            else:
                continue
            Lt, Wt, _ = dl.kich_thuoc[(i, kien[t])]
            G.add_edge(a, b, weight=int(round(Lt * Wt * 1e4)))
            kien_duoi[(a, b)] = d

        cot, da_ghep = [], set()
        for a, b in nx.max_weight_matching(G, maxcardinality=True):
            a, b = min(a, b), max(a, b)
            d = kien_duoi[(a, b)]
            t = b if d == a else a
            cot.append((dl.kich_thuoc[(i, kien[d])][:2], (kien[d], kien[t])))
            da_ghep |= {a, b}
        for j, k in enumerate(kien):
            if j not in da_ghep:
                cot.append((dl.kich_thuoc[(i, k)][:2], (k,)))
        cot.sort(key=lambda c: c[0], reverse=True)
        self._cot[khoa] = cot
        return cot

    def cac_huong(self, day):
        """Các cách đặt đáy (dọc xe, ngang xe); chỉ xoay được khi cạnh dài lọt bề ngang thùng."""
        l, w = day
        huong = [(l, w)]
        if l <= self.dl.rong + EPS:
            huong.append((w, l))
        return huong

    def dai_khi_dung_rieng(self, day):
        """Chiều dài dọc xe khi cột đứng một mình một hàng, xoay cho ngắn nhất nếu được."""
        l, w = day
        return w if l <= self.dl.rong + EPS else l

    def ghep_hang(self, s, t):
        """Ghép hai cột vào một hàng ngang thùng. Trả về (ΔL, dài hàng) với ΔL là chiều dài tiết kiệm được."""
        tot = None
        for ls, ws in self.cac_huong(s):
            for lt, wt in self.cac_huong(t):
                if ws + wt <= self.dl.rong + EPS:
                    dL = self.dai_khi_dung_rieng(s) + self.dai_khi_dung_rieng(t) - max(ls, lt)
                    if tot is None or dL > tot[0]:
                        tot = (dL, max(ls, lt))
        return tot

    def xep(self, cac_luot):
        """cac_luot: tuple (i, hàng của i) theo thứ tự ghé. Trả về (L_req, chiều dài từng hàng) hoặc None."""
        if cac_luot in self._kq:
            return self._kq[cac_luot]
        dl = self.dl

        # Bước 1: kiện quá cao hoặc không lọt bề ngang thì không xếp được
        for i, dem in cac_luot:
            for k, n in dem:
                _, w, h = dl.kich_thuoc[(i, k)]
                if n and (h > dl.cao + EPS or w > dl.rong + EPS):
                    self._kq[cac_luot] = None
                    return None

        # Bước 3: ghép cột thành hàng, mỗi hàng một hoặc hai cột
        hang = []  # [chiều dài, cột còn đứng một mình hoặc None]
        for i, dem in cac_luot:
            # Bước 2: chồng kiện của từng NCC thành cột (hàm chong_cot)
            cot = sorted(self.chong_cot(i, dem), key=lambda c: -self.dai_khi_dung_rieng(c[0]))

            # hàng cuối của NCC trước còn một cột: ghép với cột của NCC này nếu tiết kiệm được
            if hang and hang[-1][1] is not None and cot:
                c0 = hang[-1][1]
                tot = None
                for j, c in enumerate(cot):
                    g = self.ghep_hang(c0[0], c[0])
                    if g and (tot is None or g[0] > tot[0] + EPS):
                        tot = (g[0], g[1], j)
                if tot and tot[0] > EPS:
                    cot.pop(tot[2])
                    hang[-1] = [tot[1], None]

            while cot:
                s = cot.pop(0)
                tot = None
                for j, t in enumerate(cot):
                    g = self.ghep_hang(s[0], t[0])
                    if g and (tot is None or g[0] > tot[0] + EPS):
                        tot = (g[0], g[1], j)
                if tot and tot[0] > EPS:
                    cot.pop(tot[2])
                    hang.append([tot[1], None])
                else:
                    hang.append([self.dai_khi_dung_rieng(s[0]), s])

        dai = [h[0] for h in hang]
        self._kq[cac_luot] = (sum(dai), dai)
        return self._kq[cac_luot]


class DanhGia:
    """Algorithm 1: E(r, d) tính cước một lượt của tuyến r vào ngày d."""

    def __init__(self, dl):
        """Bộ nhớ đệm để mỗi gói, gói đại diện và thứ tự ghé chỉ tính một lần."""
        self.dl = dl
        self.xs = XepSan(dl)
        self._goi = {}
        self._dai_dien = {}
        self._thu_tu = {}

    def chia_goi(self, i, f, d):
        """G3: xếp kiện theo diện tích đáy giảm dần rồi chia vòng tròn vào f gói."""
        khoa = (i, f, d)
        if khoa in self._goi:
            return self._goi[khoa]
        dl = self.dl
        ds = []
        for k in sorted(dl.q[(i, d)]):
            L, W, _ = dl.kich_thuoc[(i, k)]
            ds += [(-(L * W), k)] * dl.q[(i, d)][k]
        ds.sort()
        goi = []
        for g in range(f):
            dem = Counter(k for j, (_, k) in enumerate(ds) if j % f == g)
            goi.append(tuple(sorted(dem.items())))
        self._goi[khoa] = goi
        return goi

    def goi_dai_dien(self, i, f, d):
        """Gói cần sàn dài nhất khi xếp riêng; hoà thì gói nhiều kiện hơn."""
        khoa = (i, f, d)
        if khoa in self._dai_dien:
            return self._dai_dien[khoa]
        tot = None
        for dem in self.chia_goi(i, f, d):
            if not dem:
                continue
            kq = self.xs.xep(((i, dem),))
            L = math.inf if kq is None else kq[0]
            n = sum(x for _, x in dem)
            if tot is None or L > tot[0] + EPS or (abs(L - tot[0]) <= EPS and n > tot[1]):
                tot = (L, n, dem)
        self._dai_dien[khoa] = tot[2] if tot else ()
        return self._dai_dien[khoa]

    def thu_tu(self, S):
        """Thứ tự ghé: vòng ngắn nhất từ nhà máy qua các điểm dừng của S, tính một lần cho mỗi S."""
        S = tuple(sorted(S))
        if S in self._thu_tu:
            return self._thu_tu[S]
        dl = self.dl
        tot = None
        for p in itertools.permutations(sorted({dl.nut[i] for i in S})):
            chang = [dl.nha_may, *p, dl.nha_may]
            km = sum(dl.km[a, b] for a, b in zip(chang, chang[1:]))
            if tot is None or km < tot[0] - EPS:
                tot = (km, p)
        self._thu_tu[S] = [i for n in tot[1] for i in S if dl.nut[i] == n]
        return self._thu_tu[S]

    def km_phut(self, ds_ncc):
        """Quãng đường, thời gian chạy và số điểm dừng khi ghé ds_ncc theo đúng thứ tự."""
        dl = self.dl
        nut = list(dict.fromkeys(dl.nut[i] for i in ds_ncc))
        chang = [dl.nha_may, *nut, dl.nha_may]
        km = sum(dl.km[a, b] for a, b in zip(chang, chang[1:]))
        phut = sum(dl.phut[a, b] for a, b in zip(chang, chang[1:]))
        return km, phut, len(nut)

    def chon_xe(self, L_req, km, so_diem):
        """Xe rẻ nhất trong các xe có sàn đủ dài; hoà thì xe nhỏ hơn."""
        ten = [x[0] for x in self.dl.xe]
        vua = [x[0] for x in self.dl.xe if L_req <= x[1] + EPS]
        if not vua:
            return None
        return min(vua, key=lambda xe: (self.dl.cuoc(xe, km, so_diem), ten.index(xe)))

    def ngay(self, S, phi, d, hien_tai=False):
        """E(r, d) với r = (S, phi). Trả về None nếu tuyến mới không xếp vừa xe lớn nhất."""
        dl = self.dl
        co_hang = [i for i in self.thu_tu(S) if sum(dl.q[(i, d)].values()) > 0]
        if not co_hang:
            return {"cuoc": 0.0, "km": 0.0, "xe": "", "L_req": 0.0, "phut": 0.0}

        # quãng đường theo thứ tự ghé chuẩn, bỏ qua NCC không có hàng trong ngày
        km, phut_chay, so_diem = self.km_phut(co_hang)

        # mỗi NCC lên xe bằng gói đại diện, rồi xếp sàn cả chuyến
        cac_luot = tuple((i, self.goi_dai_dien(i, phi[i], d)) for i in co_hang)
        phut_xep_do = sum(2 * n * dl.phut_xep_do[loai_goc(k)] for _, dem in cac_luot for k, n in dem)
        kq = self.xs.xep(cac_luot)
        if kq is None:
            return None
        L_req, dai_hang = kq

        # chọn xe rẻ nhất xếp vừa và tính cước theo (10)
        xe = self.chon_xe(L_req, km, so_diem)
        if xe is not None:
            return {"cuoc": dl.cuoc(xe, km, so_diem), "km": km, "xe": xe, "L_req": L_req,
                    "phut": phut_chay + phut_xep_do, "cac_luot": cac_luot}
        if not hien_tai:
            return None

        # tuyến hiện tại không vừa một xe: thêm xe lớn nhất, mỗi hàng nằm trọn trong một xe
        L_max = dl.xe[-1][1]
        con = list(dai_hang)
        ds_xe = []
        while sum(con) > L_max + EPS:
            da_xep = 0.0
            while con and da_xep + con[0] <= L_max + EPS:
                da_xep += con.pop(0)
            ds_xe.append(dl.xe[-1][0])
        if con:
            ds_xe.append(self.chon_xe(sum(con), km, so_diem))
        return {"cuoc": sum(dl.cuoc(x, km, so_diem) for x in ds_xe), "km": km, "xe": "+".join(ds_xe),
                "L_req": L_req, "phut": phut_chay + phut_xep_do}

    def ca_ky(self, S, phi, hien_tai=False):
        """E(r, d) cho mọi ngày; None nếu có ngày không khả thi."""
        kq = []
        for d in self.dl.ngay:
            e = self.ngay(S, phi, d, hien_tai)
            if e is None:
                return None
            kq.append(e)
        return kq
