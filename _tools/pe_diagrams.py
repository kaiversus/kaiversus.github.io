"""Sinh sơ đồ SVG cho series PE file (_courses/malware/chapter_2*).

    python _tools/pe_diagrams.py [thư_mục_png_xem_trước]
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Circle

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/images/courses/malware/chapter2/diagrams"
PREVIEW = Path(sys.argv[1]) if len(sys.argv) > 1 else None

for f in ["CascadiaMono.ttf", "segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "seguisym.ttf"]:
    p = Path("C:/Windows/Fonts") / f
    if p.exists():
        fm.fontManager.addfont(str(p))

MONO = ["Cascadia Mono", "Segoe UI Symbol", "DejaVu Sans Mono"]
SANS = ["Segoe UI", "Segoe UI Symbol", "DejaVu Sans"]
plt.rcParams.update({"svg.fonttype": "path", "svg.hashsalt": "kaiversus", "font.family": MONO})

BG, PANEL, LINE, LINE2 = "#101411", "#161b17", "#2a322c", "#3a443d"
TEXT, SUB, MUTE = "#e4ece6", "#a1aca4", "#66716a"
ACC, BLUE, VIOLET, AMBER, CORAL, GRAY = "#7ed69a", "#8cc4e8", "#c9b6f0", "#e9c98b", "#f2a7a0", "#8a958d"


def tint(c, a=0.16, base=BG):
    c1 = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    c0 = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(b + (x - b) * a):02x}" for x, b in zip(c1, c0))


class D:
    def __init__(s, w, h, title, sub=None):
        s.w, s.h = w, h
        s.fig = plt.figure(figsize=(w / 72, h / 72), dpi=72)
        s.fig.patch.set_facecolor(BG)
        s.ax = s.fig.add_axes([0, 0, 1, 1])
        s.ax.set_xlim(0, w)
        s.ax.set_ylim(h, 0)
        s.ax.axis("off")
        s.text(28, 30, title, size=17, font=SANS, weight="semibold")
        if sub:
            s.text(28, 53, sub, size=11.5, color=MUTE)

    def text(s, x, y, t, size=12, color=TEXT, font=MONO, weight="normal", ha="left", va="center_baseline", z=6, **k):
        return s.ax.text(x, y, t, fontsize=size, color=color, family=font, fontweight=weight,
                         ha=ha, va=va, zorder=z, **k)

    def box(s, x, y, w, h, fc=PANEL, ec=LINE, lw=1, r=4, z=2, ls="-", alpha=1):
        s.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                      fc=fc, ec=ec, lw=lw, zorder=z, linestyle=ls, alpha=alpha))

    def block(s, x, y, w, h, color, label, note=None, off=None, ls="-", size=12):
        s.box(x, y, w, h, fc=tint(color, 0.2), ec=color, lw=1, r=2, ls=ls)
        s.text(x + 10, y + h / 2, label, size=size, color=color, weight="bold")
        if note:
            s.text(x + 10 + len(label) * size * 0.6 + 10, y + h / 2, note, size=10.5, color=SUB)
        if off:
            s.text(x + w - 8, y + h / 2, off, size=10.5, color=MUTE, ha="right")

    def arrow(s, x1, y1, x2, y2, color=ACC, lw=1.4, rad=0, ls="-", z=5):
        s.ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=0.55,head_width=0.28",
                                       mutation_scale=14, connectionstyle=f"arc3,rad={rad}", color=color,
                                       lw=lw, linestyle=ls, zorder=z, shrinkA=0, shrinkB=0))

    def path(s, pts, color=ACC, lw=1.4, ls="-", z=5):
        xs, ys = zip(*pts[:-1])
        s.ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z, solid_joinstyle="miter",
                  solid_capstyle="butt")
        s.arrow(*pts[-2], *pts[-1], color=color, lw=lw, ls=ls, z=z)

    def line(s, pts, color=LINE2, lw=1, ls="-", z=3):
        xs, ys = zip(*pts)
        s.ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z)

    def badge(s, x, y, n, color=ACC):
        s.ax.add_patch(Circle((x, y), 9.5, fc=color, ec="none", zorder=7))
        s.text(x, y + 0.5, str(n), size=11, color=BG, weight="bold", ha="center", z=8)

    def chip(s, x, y, key, val, color=TEXT):
        w = (len(key) + len(val)) * 6.9 + 30
        s.box(x, y - 13, w, 26, fc=PANEL, ec=LINE, r=3)
        s.text(x + 10, y, key, size=11, color=MUTE)
        s.text(x + 18 + len(key) * 6.9, y, val, size=11, color=color, weight="bold")
        return x + w

    def legend(s, x, y, items):
        for color, name in items:
            s.box(x, y - 6, 12, 12, fc=tint(color, 0.35), ec=color, r=2)
            s.text(x + 18, y, name, size=11, color=SUB)
            x += 18 + len(name) * 6.9 + 22

    def remember(s, t):
        y = s.h - 46
        s.box(28, y, s.w - 56, 30, fc=tint(ACC, 0.09), ec=tint(ACC, 0.45), r=3)
        s.text(42, y + 15, "NHỚ", size=11, color=ACC, weight="bold")
        s.text(86, y + 15, t, size=11.5, color=TEXT)

    def save(s, name):
        OUT.mkdir(parents=True, exist_ok=True)
        s.fig.savefig(OUT / f"{name}.svg", facecolor=BG)
        if PREVIEW:
            s.fig.savefig(PREVIEW / f"{name}.png", facecolor=BG, dpi=110)
        plt.close(s.fig)


def map_band(d, x1, a1, b1, x2, a2, b2, color):
    d.ax.add_patch(Polygon([(x1, a1), (x2, a2), (x2, b2), (x1, b1)], closed=True,
                           fc=tint(color, 0.1), ec="none", zorder=1))
    d.line([(x1, a1), (x2, a2)], color=tint(color, 0.5), lw=0.8, ls=(0, (3, 3)))
    d.line([(x1, b1), (x2, b2)], color=tint(color, 0.5), lw=0.8, ls=(0, (3, 3)))


# ── 2a ───────────────────────────────────────────────────────────────
def pe_layout():
    d = D(880, 650, "Bản đồ PE file: trên đĩa và trong bộ nhớ",
          "Cùng một file, hai hệ tọa độ: Raw offset (vị trí trong file) và RVA (vị trí sau khi loader nạp)")
    LX, LW, RX, RW = 128, 262, 560, 262
    d.text(LX, 88, "TRÊN ĐĨA", size=11, color=SUB, weight="bold")
    d.text(LX + 68, 88, "· file offset", size=11, color=MUTE)
    d.text(RX, 88, "TRONG BỘ NHỚ", size=11, color=SUB, weight="bold")
    d.text(RX + 96, 88, "· RVA = VA − ImageBase", size=11, color=MUTE)

    d.block(LX, 104, LW, 28, ACC, "DOS Header", "MZ · e_lfanew", "0x0000")
    d.block(LX, 134, LW, 18, GRAY, "DOS Stub", None, "0x0040", size=11)
    d.block(LX, 154, LW, 18, GRAY, "Rich Header", "XOR", "0x0080", size=11)
    d.block(LX, 176, LW, 20, ACC, "PE\\0\\0", "signature", "0x00E8", size=11)
    d.block(LX, 198, LW, 22, ACC, "File Header", "Machine · NumberOfSections", size=11)
    d.box(LX, 222, LW, 36, fc=tint(ACC, 0.2), ec=ACC, r=2)
    d.text(LX + 10, 233, "Optional Header", size=11, color=ACC, weight="bold")
    d.text(LX + 10, 249, "AddressOfEntryPoint · ImageBase · DataDir[16]", size=10, color=SUB)
    d.block(LX, 260, LW, 22, ACC, "Section Table", "5 × SECTION_HEADER", size=11)
    d.box(LX, 284, LW, 8, fc=BG, ec=LINE2, r=1, ls=(0, (2, 2)))
    d.block(LX, 294, LW, 66, BLUE, ".text", "code máy", "0x0400")
    d.block(LX, 362, LW, 40, VIOLET, ".rdata", "hằng · IAT", "0x1400")
    d.block(LX, 404, LW, 20, VIOLET, ".data", None, "0x1C00", size=11)
    d.block(LX, 426, LW, 36, AMBER, ".rsrc", "icon · file nhúng", "0x1E00")
    d.block(LX, 464, LW, 18, GRAY, ".reloc", None, "0x2800", size=11)
    d.block(LX, 490, LW, 30, CORAL, "Overlay", "sau section cuối", "0x2A00", ls=(0, (4, 3)))

    # NT Headers ngoặc + e_lfanew
    d.line([(LX - 8, 177), (LX - 12, 177), (LX - 12, 257), (LX - 8, 257)], color=ACC, lw=1.2)
    d.text(LX - 22, 217, "NT Headers", size=10.5, color=ACC, ha="center", rotation=90)
    d.path([(LX, 118), (62, 118), (62, 186), (LX - 30, 186)], color=AMBER, lw=1.3)
    d.text(56, 152, "e_lfanew", size=10.5, color=AMBER, ha="right")
    d.text(56, 166, "= 0xE8", size=10.5, color=AMBER, ha="right")

    d.block(RX, 104, RW, 86, ACC, "Headers", "SizeOfHeaders", "0x0000")
    d.box(RX, 192, RW, 14, fc=BG, ec=LINE2, r=1, ls=(0, (2, 2)))
    d.text(RX + 10, 199, "padding tới 0x1000", size=9.5, color=MUTE)
    d.block(RX, 208, RW, 86, BLUE, ".text", "R-X", "0x1000")
    d.block(RX, 296, RW, 52, VIOLET, ".rdata", "R--", "0x2000")
    d.block(RX, 350, RW, 22, VIOLET, ".data", "RW-", "0x3000", size=11)
    d.box(RX, 372, RW, 34, fc=tint(VIOLET, 0.07), ec=VIOLET, r=2, ls=(0, (3, 3)))
    d.text(RX + 10, 389, "VirtualSize > Raw: phần .bss cấp thêm", size=10, color=SUB)
    d.block(RX, 408, RW, 46, AMBER, ".rsrc", "R--", "0x4000")
    d.block(RX, 456, RW, 22, GRAY, ".reloc", None, "0x5000", size=11)
    d.text(RX + RW, 492, "SizeOfImage = 0x6000", size=10.5, color=MUTE, ha="right")

    x1, x2 = LX + LW, RX
    map_band(d, x1, 104, 282, x2, 104, 190, ACC)
    map_band(d, x1, 294, 360, x2, 208, 294, BLUE)
    map_band(d, x1, 362, 402, x2, 296, 348, VIOLET)
    map_band(d, x1, 404, 424, x2, 350, 372, VIOLET)
    map_band(d, x1, 426, 462, x2, 408, 454, AMBER)
    map_band(d, x1, 464, 482, x2, 456, 478, GRAY)
    d.line([(x1, 505), (x1 + 60, 505)], color=CORAL, lw=1, ls=(0, (3, 3)))
    d.line([(x1 + 62, 499), (x1 + 74, 511)], color=CORAL, lw=1.6)
    d.line([(x1 + 62, 511), (x1 + 74, 499)], color=CORAL, lw=1.6)
    d.text(x1 + 82, 505, "loader bỏ qua", size=10.5, color=CORAL)

    x = d.chip(28, 548, "FileAlignment", "0x200", BLUE)
    x = d.chip(x + 10, 548, "SectionAlignment", "0x1000", BLUE)
    d.chip(x + 10, 548, "ImageBase", "0x140000000", BLUE)
    d.legend(28, 580, [(ACC, "headers"), (BLUE, "code"), (VIOLET, "data"), (AMBER, "resource"),
                       (GRAY, "phụ trợ"), (CORAL, "chỗ malware hay giấu")])
    d.remember("MZ → e_lfanew → PE\\0\\0 → Section Table → từng section. Trên đĩa xếp khít, vào RAM giãn theo 0x1000.")
    d.save("pe-layout")


def dos_hex():
    d = D(880, 490, "DOS Header trong hex editor: chỉ cần nhớ 2 trường",
          "64 byte đầu của mọi PE file. Loader chỉ đọc e_magic và e_lfanew, phần còn lại là di sản MS-DOS")
    rows = [
        ("00000000", "4D 5A 90 00 03 00 00 00 04 00 00 00 FF FF 00 00", "MZ.............."),
        ("00000010", "B8 00 00 00 00 00 00 00 40 00 00 00 00 00 00 00", "........@......."),
        ("00000020", "00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00", "................"),
        ("00000030", "00 00 00 00 00 00 00 00 00 00 00 00 E8 00 00 00", "................"),
        None,
        ("000000E0", "00 00 00 00 00 00 00 00 50 45 00 00 64 86 07 00", "........PE..d..."),
    ]
    HX, AX, CW, Y0, RH = 140, 600, 26, 116, 34

    def bx(i):
        return HX + i * CW + (10 if i >= 8 else 0)

    d.text(40, 88, "Offset", size=10.5, color=MUTE)
    for i in range(16):
        d.text(bx(i) + 8, 88, f"{i:02X}", size=10.5, color=MUTE, ha="center")
    d.text(AX, 88, "ASCII", size=10.5, color=MUTE)
    d.line([(40, 98), (840, 98)], color=LINE)
    y = Y0
    rowy = {}
    for r in rows:
        if r is None:
            d.box(HX - 4, y - 11, 8 * CW + 4, 22, fc=tint(GRAY, 0.1), ec=LINE2, r=2, ls=(0, (3, 3)))
            d.text(HX + 6, y, "0x40–0xDF: DOS Stub + Rich", size=10.5, color=SUB)
            y += RH
            continue
        off, hx, asc = r
        rowy[off] = y
        d.text(40, y, off, size=11.5, color=MUTE)
        for i, b in enumerate(hx.split()):
            d.text(bx(i) + 8, y, b, size=12, color=TEXT if b != "00" else MUTE, ha="center")
        d.text(AX, y, asc, size=12, color=SUB)
        y += RH

    def hl(row, a, b, color, n, ax_a=None):
        yy = rowy[row]
        d.box(bx(a) - 4, yy - 12, bx(b) - bx(a) + 24, 24, fc=tint(color, 0.22), ec=color, lw=1.3, r=3, z=1)
        if ax_a is not None:
            d.box(AX + ax_a * 7.25 - 2, yy - 12, (b - a + 1) * 7.25 + 4, 24, fc=tint(color, 0.22), ec=color,
                  lw=1, r=3, z=1)
        d.badge(bx(a) - 4, yy - 15, n, color)

    hl("00000000", 0, 1, ACC, 1, 0)
    hl("00000030", 12, 15, AMBER, 2)
    hl("000000E0", 8, 11, ACC, 3, 8)
    ye = rowy["000000E0"]
    d.path([(bx(13) + 8, rowy["00000030"] + 12), (bx(13) + 8, ye - 22),
            (bx(10) + 8, ye - 22), (bx(10) + 8, ye - 13)], color=AMBER, lw=1.3)
    d.text(bx(13) + 18, ye - 36, "nhảy tới 0xE8", size=10.5, color=AMBER)

    y = 336
    d.badge(48, y, 1, ACC)
    d.text(66, y, "e_magic @0x00", size=12, color=ACC, weight="bold")
    d.text(220, y, "4D 5A = \"MZ\". Thiếu chữ ký này Windows từ chối nạp file.", size=11.5, color=SUB)
    y += 30
    d.badge(48, y, 2, AMBER)
    d.text(66, y, "e_lfanew @0x3C", size=12, color=AMBER, weight="bold")
    d.text(220, y, "E8 00 00 00 → đọc little-endian (ngược) → 0x000000E8", size=11.5, color=SUB)
    y += 30
    d.badge(48, y, 3, ACC)
    d.text(66, y, "PE\\0\\0 @0xE8", size=12, color=ACC, weight="bold")
    d.text(220, y, "50 45 00 00 = NT Headers bắt đầu. Ngay sau đó: 64 86 = Machine x64.", size=11.5, color=SUB)
    d.remember("Mở hex: kiểm MZ ở 0x00, đọc 4 byte ở 0x3C (ngược), nhảy tới đó phải thấy \"PE\". Lệch là đáng ngờ.")
    d.save("dos-header-hex")


def packer_flow():
    d = D(880, 560, "Packer (UPX): EntryPoint không phải OEP",
          "File trên đĩa chỉ chứa payload đã nén và một stub nhỏ. Code thật chỉ xuất hiện trong RAM")
    LX, RX, W = 40, 520, 300
    d.text(LX, 88, "TRÊN ĐĨA", size=11, color=SUB, weight="bold")
    d.text(RX, 88, "TRONG RAM, SAU KHI STUB CHẠY", size=11, color=SUB, weight="bold")

    d.block(LX, 104, W, 30, ACC, "Headers", "EP = 0x6A2F0 (trong UPX1)")
    d.box(LX, 140, W, 96, fc=BG, ec=MUTE, r=2, ls=(0, (4, 3)))
    d.text(LX + 10, 160, "UPX0", size=12, color=MUTE, weight="bold")
    d.text(LX + 10, 182, "SizeOfRawData   = 0", size=10.5, color=SUB)
    d.text(LX + 10, 198, "VirtualSize     = 0x50000", size=10.5, color=SUB)
    d.text(LX + 10, 220, "trống trên đĩa — chỗ chờ code giải nén", size=10.5, color=MUTE)
    d.box(LX, 242, W, 96, fc=tint(CORAL, 0.16), ec=CORAL, r=2)
    d.text(LX + 10, 260, "UPX1", size=12, color=CORAL, weight="bold")
    d.text(LX + 10, 282, "payload đã nén · entropy 7.9", size=10.5, color=SUB)
    d.box(LX + 10, 298, W - 20, 30, fc=tint(CORAL, 0.35), ec=CORAL, r=2)
    d.text(LX + 20, 313, "stub giải nén", size=11, color=TEXT, weight="bold")
    d.text(LX + W - 20, 313, "← EP", size=11, color=CORAL, weight="bold", ha="right")
    d.block(LX, 344, W, 26, AMBER, ".rsrc", "icon, manifest")

    d.block(RX, 104, W, 30, ACC, "Headers")
    d.box(RX, 140, W, 96, fc=tint(BLUE, 0.2), ec=BLUE, r=2)
    d.text(RX + 10, 160, "UPX0", size=12, color=BLUE, weight="bold")
    d.text(RX + 10, 182, "code gốc đã giải nén", size=10.5, color=SUB)
    d.box(RX + 10, 200, W - 20, 26, fc=tint(BLUE, 0.4), ec=BLUE, r=2)
    d.text(RX + 20, 213, "OEP: main() thật", size=11, color=TEXT, weight="bold")
    d.box(RX, 242, W, 96, fc=tint(CORAL, 0.1), ec=CORAL, r=2)
    d.text(RX + 10, 260, "UPX1", size=12, color=CORAL, weight="bold")
    d.box(RX + 10, 298, W - 20, 30, fc=tint(CORAL, 0.35), ec=CORAL, r=2)
    d.text(RX + 20, 313, "stub", size=11, color=TEXT, weight="bold")
    d.text(RX + W - 46, 313, "dựng IAT", size=10.5, color=VIOLET, ha="right")
    d.badge(RX + W - 30, 313, 3, VIOLET)
    d.text(RX + 10, 282, "payload nén (đã dùng xong)", size=10.5, color=MUTE)
    d.block(RX, 344, W, 26, AMBER, ".rsrc")

    d.arrow(LX + W + 14, 236, RX - 14, 236, color=MUTE, lw=1.2)
    d.badge(430, 220, 1, ACC)
    d.text(430, 252, "loader nạp,", size=10.5, color=SUB, ha="center")
    d.text(430, 266, "nhảy tới EP", size=10.5, color=SUB, ha="center")
    d.ax.add_patch(FancyArrowPatch((RX + W - 10, 302), (RX + W - 10, 216), arrowstyle="-|>,head_length=0.55,head_width=0.28",
                                   mutation_scale=14, connectionstyle="arc3,rad=0.6", color=AMBER, lw=1.4, zorder=5))
    d.badge(RX + W + 30, 262, 2, AMBER)
    d.arrow(RX + 236, 298, RX + 236, 227, color=CORAL, lw=1.6)
    d.badge(RX + 236, 266, 4, CORAL)

    y = 404
    for n, c, k, v in [(1, ACC, "Loader", "nạp file và nhảy tới AddressOfEntryPoint — đó là stub, chưa phải malware."),
                       (2, AMBER, "Giải nén", "stub giải nén UPX1 vào vùng trống UPX0 trong RAM."),
                       (3, VIOLET, "Dựng IAT", "stub tự gọi LoadLibrary / GetProcAddress để điền lại import."),
                       (4, CORAL, "Tail jump", "một lệnh JMP xa sang UPX0 = nhảy tới OEP. Dump bộ nhớ tại đây.")]:
        d.badge(48, y, n, c)
        d.text(66, y, k, size=12, color=c, weight="bold")
        d.text(170, y, v, size=11.5, color=SUB)
        y += 28
    d.remember("Raw = 0 nhưng VirtualSize lớn, EP nằm ở section cuối → đã pack. Bắt cú JMP cuối của stub để tới OEP.")
    d.save("packer-flow")


def tls_timeline():
    d = D(880, 420, "TLS callback chạy trước EntryPoint",
          "Debugger mặc định dừng ở EntryPoint, lúc đó TLS callback của malware đã chạy xong")
    stages = [("CreateProcess", None, MUTE), ("Nạp image", "+ DLL", MUTE), ("Resolve IAT", None, MUTE),
              ("TLS callbacks", "DataDir[9]", CORAL), ("EntryPoint", "AddressOfEntryPoint", AMBER),
              ("main()", None, MUTE)]
    x, y, w, h, gap = 28, 150, 118, 54, 22
    xs = []
    for name, note, c in stages:
        strong = c != MUTE
        d.box(x, y, w, h, fc=tint(c, 0.22 if strong else 0.12), ec=c if strong else LINE2, lw=1.3 if strong else 1, r=4)
        d.text(x + w / 2, y + (20 if note else h / 2), name, size=11.5, color=c if strong else TEXT,
               weight="bold", ha="center")
        if note:
            d.text(x + w / 2, y + 38, note, size=9.5, color=SUB, ha="center")
        xs.append(x)
        if x > 28:
            d.arrow(x - gap + 2, y + h / 2, x - 2, y + h / 2, color=LINE2, lw=1.2)
        x += w + gap

    tx = xs[3] + w / 2
    d.line([(tx, y), (tx, 112)], color=CORAL, lw=1.2)
    d.box(tx - 130, 84, 260, 28, fc=tint(CORAL, 0.2), ec=CORAL, r=3)
    d.text(tx, 98, "malware chạy ở đây: anti-debug, giải mã", size=10.5, color=CORAL, ha="center", weight="bold")
    ex = xs[4] + w / 2
    d.arrow(ex, 252, ex, y + h + 4, color=AMBER, lw=1.4)
    d.box(ex - 120, 252, 240, 44, fc=tint(AMBER, 0.14), ec=AMBER, r=3)
    d.text(ex, 266, "debugger dừng ở đây", size=10.5, color=AMBER, ha="center", weight="bold")
    d.text(ex, 283, "→ đã quá muộn", size=10.5, color=SUB, ha="center")

    d.text(28, 326, "Bắt TLS callback:", size=11.5, color=TEXT, weight="bold")
    x = d.chip(28, 352, "x64dbg", "Options → Events → TLS Callbacks", ACC)
    d.chip(x + 10, 352, "pefile", "pe.DIRECTORY_ENTRY_TLS", ACC)
    d.remember("Thứ tự: Loader → TLS → EntryPoint → main. Luôn kiểm DataDirectory[9] trước khi đặt breakpoint ở EP.")
    d.save("tls-timeline")


# ── 2b ───────────────────────────────────────────────────────────────
def section_table():
    d = D(880, 480, "Đọc Section Table: tên · quyền · entropy",
          "Ba cột này đủ để đoán file sạch hay đã bị pack/mã hóa")
    cols = [(40, "Section"), (150, "Chứa gì"), (436, "Quyền"), (560, "Entropy")]
    for x, t in cols:
        d.text(x, 88, t, size=10.5, color=MUTE, weight="bold")
    d.line([(32, 100), (848, 100)], color=LINE)
    EX0, EX1 = 560, 820
    d.text(EX0 + 60, 88, "0", size=10, color=MUTE)
    d.text(EX1, 88, "8", size=10, color=MUTE, ha="right")

    def ex(v):
        return EX0 + (EX1 - EX0) * v / 8

    rows = [(".text", "code máy", "R-X", 6.2, BLUE), (".rdata", "chuỗi hằng, IAT, debug", "R--", 4.8, VIOLET),
            (".data", "biến toàn cục", "RW-", 2.1, VIOLET), (".rsrc", "icon, dialog, manifest", "R--", 3.9, AMBER),
            (".reloc", "bảng relocation (ASLR)", "R--", 5.1, GRAY), None,
            ("UPX1", "payload nén + stub", "RWX", 7.92, CORAL),
            (".rsrc", "PE/shellcode mã hóa", "R--", 7.61, CORAL),
            (".text", "code tự sửa (self-modifying)", "RWX", 6.4, CORAL)]
    y = 122
    for r in rows:
        if r is None:
            d.text(40, y + 4, "── mẫu đáng ngờ ──", size=10.5, color=CORAL)
            y += 30
            continue
        name, what, perm, e, c = r
        bad = c == CORAL
        if bad:
            d.box(32, y - 15, 816, 30, fc=tint(CORAL, 0.08), ec="none", r=3, z=1)
        d.text(40, y, name, size=12, color=c, weight="bold")
        d.text(150, y, what, size=11.5, color=SUB)
        for i, ch in enumerate("RWX"):
            on = perm[i] != "-"
            cx = 436 + i * 30
            hot = bad and on and ch in "WX" and perm[1] == "W" and perm[2] == "X"
            col = CORAL if hot else (TEXT if on else LINE2)
            d.box(cx, y - 11, 22, 22, fc=tint(col, 0.25) if on else BG, ec=col, r=3)
            d.text(cx + 11, y, ch if on else "·", size=11, color=col, weight="bold", ha="center")
        d.box(EX0, y - 5, EX1 - EX0, 10, fc=BG, ec=LINE, r=2)
        d.box(EX0, y - 5, ex(e) - EX0, 10, fc=c if e < 7 else CORAL, ec="none", r=2, alpha=0.85)
        d.text(EX1 + 10, y, f"{e:.1f}", size=11, color=CORAL if e >= 7 else SUB)
        y += 32
    d.line([(ex(7), 106), (ex(7), y - 14)], color=CORAL, lw=1, ls=(0, (3, 3)))
    d.text(ex(7), y - 2, "7.0", size=10, color=CORAL, ha="center")
    d.remember("Code thì R-X, data thì RW-. Thấy W và X cùng bật, hoặc entropy > 7 → nghi pack hay shellcode.")
    d.save("section-table")


def rva_to_raw():
    d = D(880, 500, "Đổi RVA sang Raw offset",
          "Độ lệch bên trong section giữ nguyên. Chỉ có điểm bắt đầu của section khác nhau")
    X0, X1 = 60, 820

    def ruler(y, label, segs, total, mark, mark_label):
        k = (X1 - X0) / total
        d.text(X0, y - 46, label, size=11, color=SUB, weight="bold")
        for a, b, name, c in segs:
            d.box(X0 + a * k, y - 14, (b - a) * k, 28, fc=tint(c, 0.2), ec=c, r=2)
            d.text(X0 + a * k + 8, y, name, size=11, color=c, weight="bold")
            d.text(X0 + a * k, y + 24, f"0x{a:X}", size=10, color=MUTE, ha="center")
        d.text(X1, y + 24, f"0x{total:X}", size=10, color=MUTE, ha="center")
        mx = X0 + mark * k
        d.line([(mx, y - 18), (mx, y + 18)], color=AMBER, lw=2.2, z=6)
        d.text(mx + 6, y - 24, mark_label, size=11.5, color=AMBER, weight="bold")
        return k

    segs_f = [(0, 0x400, "Headers", ACC), (0x400, 0x1400, ".text", BLUE), (0x1400, 0x1C00, ".rdata", VIOLET),
              (0x1C00, 0x2200, ".data", VIOLET)]
    segs_m = [(0, 0x1000, "Headers", ACC), (0x1000, 0x2000, ".text", BLUE), (0x2000, 0x3000, ".rdata", VIOLET),
              (0x3000, 0x4000, ".data", VIOLET)]
    yf, ym = 152, 278
    kf = ruler(yf, "FILE TRÊN ĐĨA · Raw offset", segs_f, 0x2200, 0x634, "Raw 0x634")
    km = ruler(ym, "BỘ NHỚ · RVA", segs_m, 0x4000, 0x1234, "RVA 0x1234")
    a0, a1, b0, b1 = X0 + 0x400 * kf, X0 + 0x1400 * kf, X0 + 0x1000 * km, X0 + 0x2000 * km
    d.ax.add_patch(Polygon([(a0, yf + 14), (a1, yf + 14), (b1, ym - 14), (b0, ym - 14)], closed=True,
                           fc=tint(BLUE, 0.1), ec="none", zorder=1))
    d.line([(a0, yf + 14), (b0, ym - 14)], color=tint(BLUE, 0.5), lw=0.8, ls=(0, (3, 3)))
    d.line([(a1, yf + 14), (b1, ym - 14)], color=tint(BLUE, 0.5), lw=0.8, ls=(0, (3, 3)))
    d.line([(X0 + 0x634 * kf, yf + 18), (X0 + 0x1234 * km, ym - 18)], color=AMBER, lw=1, ls=(0, (2, 3)))

    def brace(x0, x1, y, t):
        d.line([(x0, y), (x0, y + 6), (x1, y + 6), (x1, y)], color=AMBER, lw=1)
        d.text((x0 + x1) / 2, y + 16, t, size=10, color=AMBER, ha="center")

    brace(X0 + 0x400 * kf, X0 + 0x634 * kf, yf + 34, "+0x234")
    brace(X0 + 0x1000 * km, X0 + 0x1234 * km, ym + 34, "+0x234")

    y = 352
    steps = [(1, "Tìm section chứa RVA", "VirtualAddress ≤ 0x1234 < VirtualAddress + VirtualSize  →  .text"),
             (2, "Lấy độ lệch", "0x1234 − VirtualAddress(0x1000) = 0x234"),
             (3, "Cộng PointerToRawData", "0x234 + 0x400 = 0x634   ← mở hex editor tại đây")]
    for n, k, v in steps:
        d.badge(48, y, n, AMBER)
        d.text(66, y, k, size=12, color=TEXT, weight="bold")
        d.text(300, y, v, size=11.5, color=SUB)
        y += 28
    d.text(66, y + 2, "VA = ImageBase + RVA = 0x140000000 + 0x1234 = 0x140001234  (địa chỉ thấy trong debugger)",
           size=11, color=MUTE)
    d.remember("Raw = RVA − VirtualAddress + PointerToRawData. Hai giá trị cuối đọc ngay trong Section Header.")
    d.save("rva-to-raw")


def size_mismatch():
    d = D(880, 400, "VirtualSize so với SizeOfRawData",
          "File sạch: hai giá trị gần bằng nhau. File pack: section rỗng trên đĩa nhưng rất lớn trong RAM")
    X0, X1, MAX = 150, 800, 0x50000

    def bar(y, name, raw, virt, c, note=None):
        k = (X1 - X0) / MAX
        d.text(40, y, name, size=12, color=c, weight="bold")
        d.box(X0, y - 13, max(virt * k, 2), 11, fc="none", ec=c, r=1)
        if raw:
            d.box(X0, y + 2, max(raw * k, 2), 11, fc=c, ec="none", r=1, alpha=0.85)
        else:
            d.text(X0, y + 8, "0", size=10, color=CORAL)
        d.text(X0 + virt * k + 8, y - 7, f"0x{virt:X}", size=10, color=SUB)
        if note:
            d.text(X0 + 260, y + 8, note, size=10.5, color=CORAL)

    d.text(40, 90, "Chương trình bình thường", size=11, color=SUB, weight="bold")
    bar(120, ".text", 0x9200, 0x9134, BLUE)
    bar(150, ".rdata", 0x4400, 0x4302, VIOLET)
    bar(180, ".data", 0x600, 0x1A40, VIOLET)
    d.text(40, 222, "File bị pack (UPX)", size=11, color=CORAL, weight="bold")
    bar(252, "UPX0", 0, 0x50000, CORAL, "raw = 0, sẽ được lấp đầy lúc chạy")
    bar(282, "UPX1", 0x18A00, 0x19000, CORAL)
    bar(312, ".rsrc", 0x1200, 0x1000, AMBER)
    d.box(X1 - 210, 82, 12, 8, fc="none", ec=SUB, r=1)
    d.text(X1 - 192, 86, "VirtualSize (RAM)", size=10, color=SUB)
    d.box(X1 - 210, 98, 12, 8, fc=SUB, ec="none", r=1)
    d.text(X1 - 192, 102, "SizeOfRawData (đĩa)", size=10, color=SUB)
    d.remember("VirtualSize ≫ SizeOfRawData → code được giải nén lúc chạy. .data lớn hơn một chút thì vẫn bình thường (.bss).")
    d.save("size-mismatch")


# ── 2c ───────────────────────────────────────────────────────────────
def iat_before_after():
    d = D(900, 580, "Import: ILT giữ tên hàm, IAT bị loader ghi đè bằng địa chỉ",
          "Cùng một IMAGE_IMPORT_DESCRIPTOR, nhìn ở hai thời điểm")
    funcs = [("0x00F1", "CreateFileW"), ("0x0485", "ReadFile"), ("0x0629", "WriteFile")]
    addrs = ["0x7FFB2A1C4E10", "0x7FFB2A1C5A80", "0x7FFB2A1C61F0"]

    def panel(y0, after):
        c = ACC if after else AMBER
        d.text(28, y0, "SAU KHI NẠP (RAM)" if after else "TRƯỚC KHI NẠP (file trên đĩa)", size=11, color=c, weight="bold")
        d.box(24, y0 + 18, 190, 116, fc=PANEL, ec=LINE2, r=3)
        d.text(34, y0 + 34, "IMPORT_DESCRIPTOR", size=10.5, color=MUTE, weight="bold")
        for i, (t, v, col) in enumerate([("OriginalFirstThunk", "→ ILT", VIOLET), ("Name", "\"KERNEL32.dll\"", SUB),
                                         ("FirstThunk", "→ IAT", c)]):
            d.text(34, y0 + 62 + i * 26, t, size=10.5, color=col if col != SUB else TEXT)
            d.text(206, y0 + 62 + i * 26, v, size=10, color=col, ha="right", weight="bold")
        # ILT
        IX, HX, AX = 250, 400, 640
        d.text(IX, y0 + 34, "ILT", size=10.5, color=MUTE, weight="bold")
        d.text(HX, y0 + 34, "Hint/Name table", size=10.5, color=MUTE, weight="bold")
        d.text(AX, y0 + 34, "IAT", size=10.5, color=c, weight="bold")
        for i, (hint, fn) in enumerate(funcs):
            yy = y0 + 52 + i * 26
            d.box(IX, yy, 100, 22, fc=tint(VIOLET, 0.18), ec=VIOLET, r=2)
            d.text(IX + 8, yy + 11, "→ name", size=10.5, color=VIOLET)
            d.box(HX, yy, 190, 22, fc=PANEL, ec=LINE2, r=2)
            d.text(HX + 8, yy + 11, hint, size=10.5, color=MUTE)
            d.text(HX + 66, yy + 11, fn, size=11, color=TEXT, weight="bold")
            d.arrow(IX + 100, yy + 11, HX - 2, yy + 11, color=VIOLET, lw=1.1)
            d.box(AX, yy, 130, 22, fc=tint(c, 0.2), ec=c, r=2)
            if after:
                d.text(AX + 8, yy + 11, addrs[i], size=10.5, color=ACC, weight="bold")
                d.arrow(AX + 130, yy + 11, 808, y0 + 72 + i * 22, color=ACC, lw=1.1)
            else:
                d.text(AX + 8, yy + 11, "→ name", size=10.5, color=AMBER)
                d.arrow(AX, yy + 11, HX + 192, yy + 11, color=AMBER, lw=1.1)
        for X in (IX, AX):
            d.box(X, y0 + 130, 100 if X == IX else 130, 18, fc=BG, ec=LINE, r=2)
            d.text(X + 8, y0 + 139, "0  (kết thúc)", size=9.5, color=MUTE)
        if after:
            d.box(808, y0 + 52, 72, 74, fc=tint(BLUE, 0.18), ec=BLUE, r=3)
            d.text(844, y0 + 70, "kernel32", size=10, color=BLUE, weight="bold", ha="center")
            d.text(844, y0 + 86, ".dll", size=10, color=BLUE, ha="center")
            d.text(844, y0 + 106, "(code)", size=9.5, color=SUB, ha="center")

    panel(88, False)
    panel(280, True)
    d.text(28, 470, "Lời gọi trong code luôn là  call [IAT+n]  nên chỉ cần loader sửa IAT, không phải sửa code.",
           size=11, color=SUB)
    d.text(28, 492, "Malware tự dựng IAT (packer, reflective loader) sẽ làm đúng việc của loader ở bước này.",
           size=11, color=SUB)
    d.remember("Trên đĩa: ILT và IAT cùng trỏ vào tên hàm. Sau khi nạp: ILT giữ tên, IAT chứa địa chỉ thật.")
    d.save("iat-before-after")


def api_hiding():
    d = D(880, 516, "Ba mức giấu API: analyst nhìn thấy gì?",
          "Càng sang phải, IAT càng ít thông tin và phân tích tĩnh càng khó")
    cards = [
        ("IAT đầy đủ", ACC, 1,
         ["kernel32!CreateFileW", "kernel32!WriteFile", "ws2_32!connect", "advapi32!RegSetValueExW", "…"],
         ["tên API nằm sẵn trong IAT"],
         ["loader resolve hết", "code gọi call [IAT]"],
         ["Đọc IAT là đoán", "được hành vi."]),
        ("LoadLibrary + GetProcAddress", AMBER, 2,
         ["kernel32!LoadLibraryA", "kernel32!GetProcAddress"],
         ["\"ws2_32.dll\"", "\"connect\"  ← vẫn thấy"],
         ["h = LoadLibraryA(\"ws2_32.dll\")", "p = GetProcAddress(h, \"connect\")", "p(sock, addr, len)"],
         ["IAT quá ít + strings", "có tên API/DLL."]),
        ("API hashing", CORAL, 3,
         ["(gần như trống)"],
         ["không có tên API", "chỉ có 0x9E6E7D61"],
         ["PEB → base kernel32", "duyệt EAT, hash(tên)", "khớp 0x9E6E7D61 → gọi"],
         ["Hằng số 32-bit lạ + vòng", "ROR/XOR. Tra trên HashDB."]),
    ]
    x, w = 28, 262
    for title, c, lvl, iat, strs, run, det in cards:
        d.box(x, 80, w, 364, fc=PANEL, ec=c, lw=1.2, r=4)
        d.box(x, 80, w, 34, fc=tint(c, 0.25), ec=c, lw=1.2, r=4)
        d.text(x + 12, 97, title, size=12, color=c, weight="bold")
        y = 134
        for head, items, col in [("IAT", iat, TEXT), ("STRINGS", strs, SUB), ("LÚC CHẠY", run, SUB)]:
            d.text(x + 12, y, head, size=9.5, color=MUTE, weight="bold")
            y += 18
            for it in items:
                d.text(x + 12, y, it, size=10.5, color=col)
                y += 17
            y += 10
        d.line([(x + 12, 346), (x + w - 12, 346)], color=LINE)
        d.text(x + 12, 362, "PHÁT HIỆN", size=9.5, color=MUTE, weight="bold")
        for j, t in enumerate(det):
            d.text(x + 12, 381 + j * 17, t, size=10.5, color=c)
        d.text(x + 12, 428, "độ khó", size=9.5, color=MUTE)
        for i in range(3):
            d.box(x + 62 + i * 34, 423, 28, 9, fc=c if i < lvl else BG, ec=c if i < lvl else LINE2, r=2)
        x += w + 17
    d.remember("IAT chỉ có LoadLibrary + GetProcAddress = đang giấu API. Không có cả strings = đang hash tên API.")
    d.save("api-hiding")


def eat_lookup():
    d = D(880, 540, "Export table: tìm hàm theo tên đi qua 3 mảng song song",
          "Ví dụ evil.dll export 5 hàm, chỉ 3 hàm có tên")
    d.box(28, 86, 200, 230, fc=PANEL, ec=LINE2, r=3)
    d.text(38, 104, "EXPORT_DIRECTORY", size=10.5, color=MUTE, weight="bold")
    fields = [("Name", "\"evil.dll\"", SUB), ("Base", "1", AMBER), ("NumberOfFunctions", "5", SUB),
              ("NumberOfNames", "3", SUB), ("AddressOfNames", "", ACC), ("AddressOfNameOrdinals", "", ACC),
              ("AddressOfFunctions", "", ACC)]
    fy = {}
    for i, (k, v, c) in enumerate(fields):
        y = 130 + i * 26
        fy[k] = y
        d.text(38, y, k, size=10.5, color=AMBER if k == "Base" else TEXT if not v else SUB)
        if v:
            d.text(218, y, v, size=10.5, color=c, ha="right", weight="bold")

    NX, OX, FX, Y0, RH = 290, 470, 640, 130, 32
    d.text(NX, 104, "AddressOfNames", size=10.5, color=MUTE, weight="bold")
    d.text(OX, 104, "AddressOfNameOrdinals", size=10.5, color=MUTE, weight="bold")
    d.text(FX, 104, "AddressOfFunctions", size=10.5, color=MUTE, weight="bold")
    names, ords = ["Init", "Run", "Update"], [0, 3, 1]
    funcs = ["0x1000", "0x1180", "0x13A0", "0x1A30", "0x1C40"]
    fname = {0: "Init", 3: "Run", 1: "Update"}
    for i in range(3):
        y = Y0 + i * RH
        hot = i == 1
        d.text(NX - 8, y, f"[{i}]", size=9.5, color=MUTE, ha="right")
        d.box(NX, y - 12, 130, 24, fc=tint(ACC, 0.3) if hot else PANEL, ec=ACC if hot else LINE2, r=2)
        d.text(NX + 10, y, f"\"{names[i]}\"", size=11, color=TEXT, weight="bold" if hot else "normal")
        d.box(OX, y - 12, 100, 24, fc=tint(ACC, 0.3) if hot else PANEL, ec=ACC if hot else LINE2, r=2)
        d.text(OX + 10, y, str(ords[i]), size=11, color=TEXT, weight="bold" if hot else "normal")
    for i in range(5):
        y = Y0 + i * RH
        hot, amb = i == 3, i == 4
        ec = ACC if hot else AMBER if amb else LINE2
        d.box(FX, y - 12, 200, 24, fc=tint(ec, 0.3) if (hot or amb) else PANEL, ec=ec, r=2)
        d.text(FX + 8, y, f"[{i}]", size=9.5, color=MUTE)
        d.text(FX + 40, y, funcs[i], size=11, color=TEXT, weight="bold" if hot or amb else "normal")
        d.text(FX + 190, y, fname.get(i, "(chỉ ordinal)"), size=10, color=SUB if i in fname else MUTE, ha="right")

    d.arrow(NX + 130, Y0 + RH, OX, Y0 + RH, color=ACC, lw=1.5)
    d.badge((NX + 130 + OX) / 2, Y0 + RH - 15, 1, ACC)
    d.arrow(OX + 100, Y0 + RH, FX, Y0 + 3 * RH, color=ACC, lw=1.5)
    d.badge((OX + 100 + FX) / 2 + 12, Y0 + 2 * RH - 12, 2, ACC)
    d.badge(FX + 225, Y0 + 3 * RH, 3, ACC)
    d.path([(228, fy["Base"]), (246, fy["Base"]), (246, Y0 + 4 * RH + 60), (FX + 100, Y0 + 4 * RH + 60),
            (FX + 100, Y0 + 4 * RH + 13)], color=AMBER, lw=1.4)
    d.badge(FX + 225, Y0 + 4 * RH, 4, AMBER)

    y = 378
    for n, c, k, v in [(1, ACC, "GetProcAddress(h,\"Run\")", "tìm nhị phân \"Run\" trong AddressOfNames → vị trí [1]"),
                       (2, ACC, "AddressOfNameOrdinals[1]", "= 3   (chỉ số, chưa cộng Base)"),
                       (3, ACC, "AddressOfFunctions[3]", "= RVA 0x1A30 → địa chỉ hàm Run"),
                       (4, AMBER, "GetProcAddress(h, 5)", "theo ordinal: 5 − Base(1) = 4 → [4] = 0x1C40, bỏ qua bảng tên")]:
        d.badge(48, y, n, c)
        d.text(66, y, k, size=11.5, color=c, weight="bold")
        d.text(310, y, v, size=11, color=SUB)
        y += 26
    d.remember("Tên → vị trí trong mảng tên → ordinal → địa chỉ. Export không tên chỉ gọi được bằng ordinal, khó đoán ý đồ.")
    d.save("eat-lookup")


def triage_flow():
    d = D(880, 566, "Quy trình triage một PE file lạ",
          "Đi từ trên xuống. Gặp nhánh nào thì rẽ sang phải trước khi phân tích tiếp")
    steps = [("Hash", "SHA256 → VirusTotal / MalwareBazaar", None),
             ("Headers", "MZ / PE hợp lệ? timestamp? có Rich Header?", None),
             ("Entry point", "EP có nằm trong .text không?", ("không", 0)),
             ("Sections", "W+X? VirtualSize ≫ Raw? entropy > 7?", ("có", 0)),
             ("Imports", "chỉ LoadLibrary + GetProcAddress? API hash?", ("có", 1)),
             ("Phụ", "overlay hay .rsrc chứa PE khác?", ("có", 2))]
    outs = [("UNPACK", "upx -d hoặc dump tại OEP", "rồi quay lại bước Headers", CORAL),
            ("DYNAMIC", "sandbox, API Monitor, x64dbg", "để thấy API được resolve", AMBER),
            ("TRÍCH XUẤT", "tách payload ra file riêng", "phân tích như một mẫu mới", VIOLET)]
    X, W, Y0, H, G = 40, 440, 84, 46, 16
    OX, OW = 600, 250
    oy = {0: 160, 1: 300, 2: 412}
    for i, (o, a, b, c) in enumerate(outs):
        y = oy[i]
        d.box(OX, y, OW, 66, fc=tint(c, 0.18), ec=c, lw=1.3, r=4)
        d.text(OX + 14, y + 18, o, size=12, color=c, weight="bold")
        d.text(OX + 14, y + 38, a, size=10.5, color=TEXT)
        d.text(OX + 14, y + 54, b, size=10, color=SUB)
    for i, (k, q, br) in enumerate(steps):
        y = Y0 + i * (H + G)
        d.box(X, y, W, H, fc=PANEL, ec=LINE2, r=4)
        d.badge(X + 20, y + H / 2, i + 1, ACC)
        d.text(X + 40, y + 15, k, size=11.5, color=ACC, weight="bold")
        d.text(X + 40, y + 32, q, size=11, color=SUB)
        if i < len(steps) - 1:
            d.arrow(X + 20, y + H, X + 20, y + H + G, color=LINE2, lw=1.2)
        if br:
            label, o = br
            ty = oy[o] + 33
            sy = y + H / 2
            mid = X + W + 50
            d.path([(X + W, sy), (mid, sy), (mid, ty), (OX, ty)], color=outs[o][3], lw=1.3)
            d.text(X + W + 8, sy - 9, label, size=10, color=outs[o][3])
    y = Y0 + len(steps) * (H + G)
    d.arrow(X + 20, y - G, X + 20, y + 4, color=ACC, lw=1.3)
    d.box(X, y + 4, W, 40, fc=tint(ACC, 0.2), ec=ACC, lw=1.3, r=4)
    d.text(X + 14, y + 24, "STATIC", size=12, color=ACC, weight="bold")
    d.text(X + 90, y + 24, "IDA / Ghidra, đi theo các API đã thấy", size=10.5, color=TEXT)
    d.ax.add_patch(FancyArrowPatch((OX + 20, oy[0]), (X + W, Y0 + H + G + H / 2 - 8),
                                   arrowstyle="-|>,head_length=0.55,head_width=0.28", mutation_scale=14,
                                   connectionstyle="arc3,rad=0.25", color=CORAL, lw=1, ls=(0, (3, 3)), zorder=4))
    d.remember("Pack → unpack trước. Giấu API → chạy động. Sạch sẽ → đọc tĩnh. Đừng mở IDA khi file còn bị pack.")
    d.save("triage-flow")


if __name__ == "__main__":
    for fn in [pe_layout, dos_hex, packer_flow, tls_timeline, section_table, rva_to_raw, size_mismatch,
               iat_before_after, api_hiding, eat_lookup, triage_flow]:
        fn()
        print("ok", fn.__name__)
