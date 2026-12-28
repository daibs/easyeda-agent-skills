#!/usr/bin/env python3
"""書き出した製造データと銅のダンプを調べる小さな検査。標準ライブラリだけで動く。

  board_checks.py min-drill --min 0.3 FILE.DRL [FILE.DRL ...]
  board_checks.py hole-gap  --min 0.3 FILE.DRL [FILE.DRL ...]
  board_checks.py via-ends  DUMP.json
  board_checks.py compare   OLD NEW [--show 6]

min-drill と hole-gap の長さは mm。DUMP.json は references/snippets.md の S2 の形。

終了コード: 0 = 指摘なし / 1 = 指摘あり / 2 = 検査が完了していない
2 を「不具合を見つけた」に数えないこと。
"""
import argparse
import difflib
import json
import math
import re
import sys
from pathlib import Path


class CannotCheck(Exception):
    """入力が読めない、または想定した形ではない。合格にも不合格にもしない。"""


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig", errors="replace")
    except OSError as e:
        raise CannotCheck(f"読めないファイル: {path} ({e})") from e


# ---- 穴あけファイル ----------------------------------------------------

NUM = r"[+-]?\d*\.?\d+"
HIT = re.compile(
    rf"^(?:X({NUM}))?(?:Y({NUM}))?(?:G85(?:X({NUM}))?(?:Y({NUM}))?)?$"
)
SILENT = re.compile(r"^(M48|M95|M30|%|G90|G05|FMAT,2)$")


def read_drill(path):
    """[(直径, x1, y1, x2, y2, 行番号)] を mm で返す。丸穴は両端が同じ点。"""
    scale, tools, current = None, {}, None
    x = y = 0.0
    holes = []
    ended = with_point = without_point = False
    for no, raw in enumerate(read_text(path).splitlines(), 1):
        line = raw.strip()
        if line == "M30":
            ended = True
        if not line or line.startswith(";") or SILENT.match(line):
            continue
        if line.startswith("METRIC"):
            scale = 1.0
            continue
        if line.startswith("INCH"):
            scale = 25.4
            continue
        m = re.match(rf"^T0*(\d+)C({NUM})$", line)
        if m:
            if scale is None:
                raise CannotCheck(f"{path}:{no} 単位の宣言より先に工具がある")
            size = float(m[2]) * scale
            if "." not in m[2] and size > 10:
                raise CannotCheck(f"{path}:{no} 小数点の無い工具径: {line!r}")
            tools[m[1]] = size
            continue
        m = re.match(r"^T0*(\d*)$", line)
        if m:
            current = m[1] or "0"
            continue
        m = HIT.match(line)
        if not m or not any(m.groups()):
            raise CannotCheck(f"{path}:{no} 読み方を知らない行: {line!r}")
        if current not in tools:
            raise CannotCheck(f"{path}:{no} 径の定義が無い工具 T{current}")
        for v in m.groups():
            with_point |= v is not None and "." in v
            if v is not None and "." not in v and v.strip("+-0"):
                without_point = True
                # 小数点の省略された座標は桁の約束が要る。推測しない。
                if len(v.strip("+-")) > 3:
                    raise CannotCheck(f"{path}:{no} 小数点の無い座標: {line!r}")
        if m[1] is not None:
            x = float(m[1]) * scale
        if m[2] is not None:
            y = float(m[2]) * scale
        x2 = float(m[3]) * scale if m[3] is not None else x
        y2 = float(m[4]) * scale if m[4] is not None else y
        holes.append((tools[current], x, y, x2, y2, no))
        x, y = x2, y2
    if not ended:
        raise CannotCheck(f"{path} に終わりの印 M30 が無い。途中で切れている")
    if not holes:
        raise CannotCheck(f"{path} に穴が 1 個も無い")
    if without_point and not with_point:
        # 短い数だけのファイルでは、省略された桁と本当の整数を見分けられない。
        raise CannotCheck(f"{path} の座標に小数点が一つも無い")
    return holes


def plating(path):
    """めっきの有無。書いていなければ空。"""
    m = re.search(r"TYPE=(\w+)", read_text(path))
    return m[1] if m else ""


def cmd_min_drill(a):
    bad = total = 0
    smallest = None
    for f in a.files:
        holes = read_drill(f)
        total += len(holes)
        print(f"読んだファイル: {f}  穴 {len(holes)} 個")
        by_size = {}
        for h in holes:
            by_size.setdefault(h[0], []).append(h)
        for d in sorted(by_size):
            hs = by_size[d]
            smallest = d if smallest is None else min(smallest, d)
            if d < a.min:
                bad += len(hs)
                pos = ", ".join(f"({h[1]:.3f}, {h[2]:.3f})" for h in hs[:5])
                rest = f" ほか {len(hs) - 5} 個" if len(hs) > 5 else ""
                print(f"  下限割れ 直径 {d:.6f} mm: {len(hs)} 個  {pos}{rest}")
    print(f"穴 {total} 個、最小の直径 {smallest:.6f} mm、下限 {a.min} mm、下限割れ {bad} 個")
    return 1 if bad else 0


def seg_distance(a, b):
    """線分どうしの最短距離。点は長さ 0 の線分として扱う。"""
    def point_seg(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        n = dx * dx + dy * dy
        t = 0 if n == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / n))
        return math.hypot(px - x1 - t * dx, py - y1 - t * dy)

    def side(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    if (side(*a, *b[:2]) * side(*a, *b[2:]) < 0
            and side(*b, *a[:2]) * side(*b, *a[2:]) < 0):
        return 0.0
    return min(point_seg(*a[:2], *b), point_seg(*a[2:], *b),
               point_seg(*b[:2], *a), point_seg(*b[2:], *a))


def cmd_hole_gap(a):
    # ネット名は見ない。同じ信号の穴でも、近すぎれば間の材料が残らない。
    holes, bad, copied = {}, [], 0
    for f in a.files:
        found, kind = read_drill(f), plating(f)
        print(f"読んだファイル: {f}  穴 {len(found)} 個")
        here = {}
        for h in found:
            key = tuple(round(v, 4) for v in h[:5])
            if key in here:
                bad.append((0.0, f"{Path(f).name}:{here[key]}", f"{Path(f).name}:{h[5]}", h[1], h[2]))
            here.setdefault(key, h[5])
            if key in holes and holes[key][1] != f:
                if plating(holes[key][1]) != kind:  # めっきの有無が違えば、写しではない
                    bad.append((0.0, f"{Path(holes[key][1]).name}:{holes[key][0][5]}",
                                f"{Path(f).name}:{h[5]}", h[1], h[2]))
                else:
                    copied += 1  # 同じ穴がビア専用のファイルにも書かれることがある
            holes.setdefault(key, (h, f))
    items = sorted(holes.values(), key=lambda v: min(v[0][1], v[0][3]) - v[0][0] / 2)
    for i, (p, pf) in enumerate(items):
        right = max(p[1], p[3]) + p[0] / 2
        for q, qf in items[i + 1:]:
            if min(q[1], q[3]) - q[0] / 2 - right >= a.min:
                break
            gap = seg_distance(p[1:5], q[1:5]) - p[0] / 2 - q[0] / 2
            if gap < a.min:
                bad.append((gap, f"{Path(pf).name}:{p[5]}", f"{Path(qf).name}:{q[5]}", p[1], p[2]))
    for gap, one, two, x, y in sorted(bad):
        print(f"  近すぎる 縁の間 {gap:.4f} mm  {one} と {two}  位置 ({x:.3f}, {y:.3f})")
    print(f"穴 {len(items)} 個（ファイル間の重複 {copied} 個は 1 個に数えた）、"
          f"下限 {a.min} mm、近すぎる組 {len(bad)}")
    return 1 if bad else 0


# ---- 銅のダンプ --------------------------------------------------------

def cmd_via_ends(a):
    try:
        dump = json.loads(read_text(a.dump))
    except json.JSONDecodeError as e:
        raise CannotCheck(f"JSON として読めない: {a.dump} ({e})") from e
    dump = dump.get("result", dump) if isinstance(dump, dict) else {}
    if dump.get("ok") is False:  # S2 が、途中で文書が替わったと知らせている
        raise CannotCheck("ダンプが ok: false。S2 で読み直す")
    lines, vias = dump.get("lines"), dump.get("vias")
    if not lines or not vias:
        raise CannotCheck("lines か vias が無い、または 0 件")
    for kind, rows, keys in (("line", lines, ("x1", "y1", "x2", "y2")),
                             ("via", vias, ("x", "y"))):
        for r in rows:
            if not all(isinstance(r.get(k), (int, float)) and math.isfinite(r[k]) for k in keys):
                raise CannotCheck(f"座標が数でない {kind}: {r}")
    print(f"読んだファイル: {a.dump}  線 {len(lines)} 本、ビア {len(vias)} 個")
    eps, mid, touching = 0.15, [], 0  # mil
    for v in vias:
        at = {}
        for l in lines:
            if l.get("net") != v.get("net"):
                continue
            p, q = (l["x1"], l["y1"]), (l["x2"], l["y2"])
            c = (v["x"], v["y"])
            if seg_distance((*c, *c), (*p, *q)) > eps:
                continue
            ends = min(math.dist(c, p), math.dist(c, q)) <= eps
            at.setdefault(l.get("layer"), []).append(ends)
        touching += bool(at)
        for layer, ends in at.items():
            if not any(ends):
                mid.append((v, layer))
    if not touching:
        raise CannotCheck("同じネットの線が通るビアが 1 個も無い。ネット名か単位の食い違いを疑う")
    for v, layer in mid:
        print(f"  線の途中にあるビア net={v.get('net')} 層={layer} ({v['x']}, {v['y']})")
    print(f"線の通るビア {touching} 個、うち線の途中にある所 {len(mid)} 件")
    return 1 if mid else 0


# ---- 二つの書き出しの比較 ----------------------------------------------

def body(path):
    """[(行番号, 中身)]。文字のファイルでなければ None。"""
    keep = []
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    for no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if line and not line.startswith((";", "G04")):  # 書き出し時刻などの注釈
            keep.append((no, line))
    if not keep:
        raise CannotCheck(f"中身が無い: {path}")
    return keep


def line_pairs(one, two):
    """違う行の組。1 行増えただけで、後ろの行が全部ずれて見えるのを防ぐ。"""
    m = difflib.SequenceMatcher(None, [s for _, s in one], [s for _, s in two], False)
    for tag, i1, i2, j1, j2 in m.get_opcodes():
        if tag == "equal":
            continue
        for k in range(max(i2 - i1, j2 - j1)):
            no, s = one[i1 + k] if i1 + k < i2 else (f"新{two[j1 + k][0]}", "（無し）")
            yield no, s, two[j1 + k][1] if j1 + k < j2 else "（無し）"


def cmd_compare(a):
    old, new = Path(a.old), Path(a.new)
    if not old.exists() or not new.exists():
        raise CannotCheck("比較する相手が無い")
    if old.resolve() == new.resolve():
        raise CannotCheck("同じ場所を二つ渡している")
    if old.is_dir() != new.is_dir():
        raise CannotCheck("フォルダーとファイルは比較できない")
    if old.is_dir():
        inner = [str(d) for top in (old, new) for d in top.iterdir() if d.is_dir()]
        if inner:
            raise CannotCheck(f"中のフォルダーは比べない。その階層を渡す: {inner}")
        left = {p.name for p in old.iterdir() if p.is_file()}
        right = {p.name for p in new.iterdir() if p.is_file()}
        pairs = [(old / n, new / n) for n in sorted(left & right)]
        lonely = sorted(left ^ right)
    else:
        pairs, lonely = [(old, new)], []
    if not pairs:
        raise CannotCheck("名前の一致するファイルが無い")
    changed = len(lonely)
    for n in lonely:
        print(f"片方にしか無いファイル: {n}")
    for p, q in pairs:
        one, two = body(p), body(q)
        if one is None or two is None:
            same = p.read_bytes() == q.read_bytes()
            changed += not same
            print(f"{p.name}: {'同じ' if same else '違う'}（文字のファイルではないので、行ごとには比べない）")
            continue
        diffs = []
        for no, s, t in line_pairs(one, two):
            # 開口の番号（D10 など）の付け替えは、寸法の差に数えない
            u, v = (re.sub(r"^%ADD\d+", "", x) for x in (s, t))
            ns, nt = re.findall(NUM, u), re.findall(NUM, v)
            same_shape = re.sub(NUM, "#", u) == re.sub(NUM, "#", v)
            size = (max((abs(float(u) - float(v)) for u, v in zip(ns, nt)), default=0)
                    if same_shape else math.inf)
            kind = "開口の定義" if "%AD" in s[:3] + t[:3] else "座標など"
            diffs.append((size, kind, no, s, t))
        extra = abs(len(one) - len(two))
        if not diffs and not extra:
            print(f"{p.name}: 同じ（{len(one)} 行）")
            continue
        changed += 1
        print(f"{p.name}: 違う行 {len(diffs)}、行数の差 {extra}")
        for kind in ("開口の定義", "座標など"):
            group = sorted((d for d in diffs if d[1] == kind), key=lambda d: -d[0])
            if not group:
                continue
            top = "形が違う" if math.isinf(group[0][0]) else f"{group[0][0]:g}（ファイルの数値のまま）"
            print(f"  {kind}: {len(group)} 行、最大の差 {top}、表示を省く行 {max(0, len(group) - a.show)}")
            for _, _, no, s, t in group[:a.show]:
                print(f"    {no}: {s}  →  {t}")
    print(f"比べたファイル {len(pairs)} 組、違いのあるファイル {changed}")
    return 1 if changed else 0


def positive(text):
    value = float(text)
    if not (math.isfinite(value) and value > 0):
        raise argparse.ArgumentTypeError("0 より大きい数にする")
    return value


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    # allow_abbrev=False: 省略した引数を推測で受け取らない
    top = argparse.ArgumentParser(allow_abbrev=False, description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="command", required=True)
    for name, fn in (("min-drill", cmd_min_drill), ("hole-gap", cmd_hole_gap)):
        p = sub.add_parser(name, allow_abbrev=False)
        p.add_argument("files", nargs="+")
        p.add_argument("--min", type=positive, required=True, help="下限 (mm)")
        p.set_defaults(run=fn)
    p = sub.add_parser("via-ends", allow_abbrev=False)
    p.add_argument("dump")
    p.set_defaults(run=cmd_via_ends)
    p = sub.add_parser("compare", allow_abbrev=False)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--show", type=int, default=6)
    p.set_defaults(run=cmd_compare)
    a = top.parse_args()
    try:
        return a.run(a)
    except CannotCheck as e:
        print(f"検査できない: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # 想定外の停止を 1（指摘あり）と混ぜない
        print(f"検査が途中で止まった: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
