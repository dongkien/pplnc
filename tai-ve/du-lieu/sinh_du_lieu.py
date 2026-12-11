# -*- coding: utf-8 -*-
"""Sinh dữ liệu GIẢ LẬP và tính mọi đáp số cho trang "Bài tập có dữ liệu cho sẵn".

Mọi số liệu do script này sinh ra là dữ liệu giả lập, không phải số liệu thật của
doanh nghiệp, địa bàn hay vùng nào. Mỗi bài dùng một seed cố định riêng.

Chạy:  python3 sinh_du_lieu.py
Kết quả: các tệp .csv cạnh script và toàn bộ đáp số in ra màn hình.
"""
import csv
import itertools
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
Z90, Z95 = 1.645, 1.96            # theo Hộp 7.3
Z_BONF_2PHIA = 2.638              # 5%/6 chia đôi hai phía, để kiểm kết luận không đổi
Z_BONF_1PHIA = 2.394              # 5%/6 ≈ 0,83% mỗi phía (khoảng tin cậy ≈ 98,3%), theo sách


def ghi_csv(ten, header, rows):
    with open(os.path.join(HERE, ten), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------------------
# BÀI 1. Khác biệt trong khác biệt 2x2 và xu hướng trước chương trình
# ---------------------------------------------------------------------------
def bai1():
    rng = np.random.default_rng(20261201)
    nam = [2019, 2020, 2021, 2022, 2023]
    so_dia_ban, dn_moi_dia_ban = 10, 15        # mỗi nhóm 10 địa bàn x 15 doanh nghiệp
    rows = []
    ma = 0
    for nhom in (1, 0):                         # 1 = địa bàn công bố chương trình năm 2022
        for b in range(so_dia_ban):
            dia_ban = f"{'A' if nhom else 'B'}{b + 1:02d}"
            hieu_ung_dia_ban = rng.normal(0, 4)
            for _ in range(dn_moi_dia_ban):
                ma += 1
                hieu_ung_dn = rng.normal(0, 12)
                for t in nam:
                    k = t - 2019
                    if nhom == 1:
                        muc = 112 + 4.5 * k + (5.0 if t == 2023 else 0.0)
                    else:
                        muc = 100 + 3.0 * k
                    y = muc + hieu_ung_dia_ban + hieu_ung_dn + rng.normal(0, 4)
                    rows.append([f"DN{ma:03d}", dia_ban, nhom, t, round(y, 1)])
    ghi_csv("bt1_nang_suat_dn.csv",
            ["ma_dn", "dia_ban", "nhom_cong_bo", "nam", "nang_suat"], rows)

    arr = np.array([[r[2], r[3], r[4]] for r in rows], dtype=float)
    tb = {}
    for g in (1, 0):
        for t in nam:
            m = arr[(arr[:, 0] == g) & (arr[:, 1] == t), 2].mean()
            tb[(g, t)] = round(m, 1)             # số in trong trang, làm tròn 1 chữ số
    print("=== BÀI 1 ===")
    print("Số doanh nghiệp mỗi nhóm:", int(len(rows) / len(nam) / 2))
    for t in nam:
        print(f"  {t}: nhóm công bố {tb[(1, t)]:.1f} | nhóm chưa công bố {tb[(0, t)]:.1f}")
    d1 = round(tb[(1, 2023)] - tb[(1, 2021)], 1)
    d0 = round(tb[(0, 2023)] - tb[(0, 2021)], 1)
    did = round(d1 - d0, 1)
    print(f"Thay đổi 2021->2023: công bố {d1:.1f}, chưa công bố {d0:.1f}, DiD = {did:.1f}")
    print(f"Chênh lệch giữa hai nhóm: 2021 = {tb[(1,2021)]-tb[(0,2021)]:.1f}, "
          f"2023 = {tb[(1,2023)]-tb[(0,2023)]:.1f}")
    # Bảng ba kỳ trước chương trình
    for t in (2019, 2020, 2021):
        print(f"  Chênh lệch nhóm năm {t}: {tb[(1,t)] - tb[(0,t)]:.1f}")
    for a, b in ((2019, 2020), (2020, 2021)):
        print(f"  Mức tăng {a}->{b}: công bố {tb[(1,b)]-tb[(1,a)]:.1f}, "
              f"chưa công bố {tb[(0,b)]-tb[(0,a)]:.1f}, "
              f"chênh {(tb[(1,b)]-tb[(1,a)])-(tb[(0,b)]-tb[(0,a)]):.1f}")
    g_tre = round(((tb[(1, 2021)] - tb[(1, 2019)]) - (tb[(0, 2021)] - tb[(0, 2019)])) / 2, 2)
    print(f"Chênh lệch mức tăng bình quân mỗi năm trước chương trình: {g_tre:.2f}")
    did_dc = round(did - 2 * g_tre, 1)
    print(f"Nếu khoảng vênh ấy kéo dài tuyến tính thêm 2 năm (2021->2023): "
          f"phần do xu hướng = {2*g_tre:.1f}, DiD sau khi trừ = {did_dc:.1f}")
    print("(Trong quy trình sinh dữ liệu: tác động thật năm 2023 = 5,0; "
          "nhóm công bố tăng nhanh hơn 1,5/năm từ trước.)")
    return tb


# ---------------------------------------------------------------------------
# BÀI 2. Đồ thị nhân quả và quy tắc cửa sau
# ---------------------------------------------------------------------------
CANH = [("Q", "D"), ("Q", "Y"), ("N", "D"), ("N", "Y"), ("D", "P"), ("Q", "P"),
        ("P", "Y"), ("D", "Y"), ("A", "D"), ("A", "H"), ("B", "H"), ("B", "Y"),
        ("D", "E"), ("Y", "E")]
QUAN_SAT = ["Q", "N", "P", "H", "E"]          # A, B không đo được


def hau_due(v):
    out, stack = set(), [v]
    while stack:
        u = stack.pop()
        for a, b in CANH:
            if a == u and b not in out:
                out.add(b)
                stack.append(b)
    return out


def duong_di(x, y):
    nut = {a for e in CANH for a in e}
    ke = {n: set() for n in nut}
    for a, b in CANH:
        ke[a].add(b)
        ke[b].add(a)
    res = []

    def dfs(p):
        u = p[-1]
        if u == y:
            res.append(list(p))
            return
        for w in ke[u]:
            if w not in p:
                dfs(p + [w])
    dfs([x])
    return res


def bi_chan(path, Z):
    E = set(CANH)
    for i in range(1, len(path) - 1):
        a, m, b = path[i - 1], path[i], path[i + 1]
        va_cham = (a, m) in E and (b, m) in E
        if va_cham:
            if m not in Z and not (hau_due(m) & Z):
                return True
        elif m in Z:
            return True
    return False


def bai2():
    print("\n=== BÀI 2 ===")
    cua_sau = [p for p in duong_di("D", "Y") if (p[1], "D") in set(CANH)]
    print("Các đường cửa sau từ D tới Y:")
    for p in cua_sau:
        print("  ", " - ".join(p))
    hd = hau_due("D")
    print("Hậu duệ của D:", sorted(hd))
    hop_le = []
    for k in range(len(QUAN_SAT) + 1):
        for Z in itertools.combinations(QUAN_SAT, k):
            Zs = set(Z)
            if Zs & hd:
                continue
            if all(bi_chan(p, Zs) for p in cua_sau):
                hop_le.append(sorted(Zs))
    print("Tập biến kiểm soát hợp lệ (chỉ dùng biến đo được):", hop_le)
    for Z in ({"Q", "N", "H"}, {"Q"}, {"N"}):
        mo = [" - ".join(p) for p in cua_sau if not bi_chan(p, Z)]
        print(f"  Với Z = {sorted(Z)}, đường cửa sau còn mở: {mo}")


# ---------------------------------------------------------------------------
# BÀI 3. Khoảng tin cậy, ba trạng thái từng vế và quy tắc hai bước
# ---------------------------------------------------------------------------
SESOI = 3.0
KICH_BAN = {   # (ước lượng vế trên, SE vế trên, ước lượng vế dưới, SE vế dưới), điểm %
    "A": (6.0, 1.2, 1.2, 1.0),
    "B": (4.5, 1.0, 0.3, 0.9),
    "C": (7.0, 1.5, -4.7, 0.75),
    "D": (1.5, 0.6, 2.0, 2.4),
}


def kt(b, se, z):
    return (b - z * se, b + z * se)


def ve_tren(b, se):
    l90, _ = kt(b, se, Z90)
    _, u95 = kt(b, se, Z95)
    if l90 > SESOI:
        return "được ủng hộ"
    if u95 < SESOI:
        return "bị bác bỏ"
    return "chưa kết luận được"


def ve_duoi(b, se):
    l90, u90 = kt(b, se, Z90)
    l95, u95 = kt(b, se, Z95)
    if l90 > -SESOI and u90 < SESOI:
        return "được ủng hộ"
    if l95 > SESOI or u95 < -SESOI:
        return "bị bác bỏ"
    return "chưa kết luận được"


def h1(t, d):
    if t == "được ủng hộ" and d == "được ủng hộ":
        return "được ủng hộ"
    if "bị bác bỏ" in (t, d):
        return "bị bác bỏ"
    return "chưa kết luận"


def bai3():
    print("\n=== BÀI 3 ===  (SESOI = 3 điểm %; KTC 90%: ±1,645 SE; KTC 95%: ±1,96 SE)")
    for k, (bt, st, bd, sd) in KICH_BAN.items():
        t, d = ve_tren(bt, st), ve_duoi(bd, sd)
        for ten, b, s in (("trên", bt, st), ("dưới", bd, sd)):
            l90, u90 = kt(b, s, Z90)
            l95, u95 = kt(b, s, Z95)
            p0 = "có" if (l95 > 0 or u95 < 0) else "không"
            print(f"  {k} vế {ten}: b={b}, SE={s} | KTC90 [{l90:.2f}; {u90:.2f}] "
                  f"| KTC95 [{l95:.2f}; {u95:.2f}] | ý nghĩa 5% so với 0: {p0}")
        print(f"  {k}: vế trên {t}; vế dưới {d}; H1 {h1(t, d)}")


# ---------------------------------------------------------------------------
# BÀI 4. Kiểm định bội: 6 vùng, dự đoán của Tâm
# ---------------------------------------------------------------------------
def bai4():
    rng = np.random.default_rng(20261235)   # seed chọn sao cho một vùng lệch vừa phải
    n_sn = [1800, 1500, 1200, 900, 1600, 1100, 700, 1300, 1000, 1400]
    n_v = [320, 280, 250, 200, 300, 220, 260, 240, 210, 270]
    p_sn = [0.32, 0.30, 0.35, 0.28, 0.31, 0.33, 0.24, 0.29, 0.34, 0.30]
    p_v = [0.20, 0.19, 0.22, 0.18, 0.21, 0.20, 0.30, 0.18, 0.21, 0.19]
    rows, kq = [], []
    for i in range(10):
        k_sn = int(rng.binomial(n_sn[i], p_sn[i]))
        k_v = int(rng.binomial(n_v[i], p_v[i]))
        a, b = k_sn / n_sn[i], k_v / n_v[i]
        d = 100 * (a - b)
        se = 100 * math.sqrt(a * (1 - a) / n_sn[i] + b * (1 - b) / n_v[i])
        d, se = round(d, 2), round(se, 2)            # số ghi trong tệp csv
        rows.append([f"Vung{i + 1:02d}", n_sn[i], k_sn, round(100 * a, 2),
                     n_v[i], k_v, round(100 * b, 2), d, se])
        kq.append((f"Vung{i + 1:02d}", d, se))
    # 12/2026: sách đổi sang 6 vùng kinh tế-xã hội. Giữ nguyên cách sinh 10 vùng
    # (cùng seed) rồi lấy 6 vùng 1-5 và 7, đánh số lại, để số liệu cũ không đổi.
    chon = [0, 1, 2, 3, 4, 6]
    rows = [[f"Vung{j + 1:02d}"] + rows[i][1:] for j, i in enumerate(chon)]
    kq = [(f"Vung{j + 1:02d}",) + kq[i][1:] for j, i in enumerate(chon)]
    ghi_csv("bt4_ngung_hoat_dong_6_vung.csv",
            ["vung", "n_sieu_nho", "ngung_sieu_nho", "ty_le_sieu_nho_pct",
             "n_vua", "ngung_vua", "ty_le_vua_pct", "chenh_lech_diem_pct", "sai_so_chuan"],
            rows)
    print("\n=== BÀI 4 ===  (chênh lệch = siêu nhỏ trừ vừa, điểm %)")
    bac_bo_khong_hc, bac_bo_hc, bac_bo_hc1, ung_ho = [], [], [], True
    for v, d, se in kq:
        u95 = d + Z95 * se
        u_b2 = d + Z_BONF_2PHIA * se
        u_b1 = d + Z_BONF_1PHIA * se
        l90 = d - Z90 * se
        print(f"  {v}: d={d:6.2f} SE={se:4.2f} z={d/se:6.2f} | cận trên KTC95 {u95:6.2f} "
              f"| cận trên z2,638 {u_b2:6.2f} | cận trên KTC98,3 {u_b1:6.2f} | cận dưới KTC90 {l90:6.2f}")
        if u95 <= 0:
            bac_bo_khong_hc.append(v)
        if u_b2 <= 0:
            bac_bo_hc.append(v)
        if u_b1 <= 0:
            bac_bo_hc1.append(v)
        if l90 <= 0:
            ung_ho = False
    print("  Vùng làm bác bỏ khi KHÔNG hiệu chỉnh (cận trên KTC95 <= 0):", bac_bo_khong_hc)
    print("  Vùng làm bác bỏ khi hiệu chỉnh Bonferroni chặt hơn (z 2,638):", bac_bo_hc)
    print("  Bonferroni theo sách, 0,83% mỗi phía (KTC ≈ 98,3%):", bac_bo_hc1)
    print("  Mọi vùng có cận dưới KTC90 > 0?", ung_ho)
    assert len(bac_bo_khong_hc) == 1 and not bac_bo_hc and not bac_bo_hc1 and not ung_ho


if __name__ == "__main__":
    bai1()
    bai2()
    bai3()
    bai4()
