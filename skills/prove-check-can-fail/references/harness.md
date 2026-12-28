# 否定対照の雛形

検査を「入力を受け取り、指摘の一覧を返す関数」の形にすると、五つの結果を分けやすい。下は Python だけで動く。

例は、本の C105 と L2 の重なり（単位は mm、回転なし）。`find_overlaps` は、部品番号から寸法を調べる所を通る。`GOOD` の C105 の位置は、説明のために離した仮の値で、実際に直した位置ではない。

```python
import copy

def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))

SIZES = {"CYA0630-4R7M": (7.0, 6.6), "CAP-1608": (1.6, 0.8)}

def size_of(part_number):
    if part_number not in SIZES:
        raise LookupError(f"寸法を知らない部品: {part_number}")
    return SIZES[part_number]

def find_overlaps(parts):
    found = set()
    names = sorted(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sides = []
            for axis in (0, 1):
                spans = []
                for n in (a, b):
                    half = size_of(parts[n]["part"])[axis] / 2
                    center = parts[n]["at"][axis]
                    spans.append((center - half, center + half))
                sides.append(overlap(*spans))
            if min(sides) > 0:
                found.add((a, b))
    return found

def negative_control(check, good, break_it, target):
    try:
        if target in check(good):
            return "比較を始められない"
    except Exception as e:
        return f"比較を始められない（正常な入力で停止: {e}）"
    bad = copy.deepcopy(good)
    break_it(bad)
    if bad == good:
        return "比較を始められない（不具合が入っていない）"
    try:
        found = check(bad)
    except Exception as e:
        return f"検査が完了していない（{e}）"
    if target in found:
        return "検出した"
    return "見つけたか分からない" if found - check(good) else "見逃した"

GOOD = {
    "L2":   {"part": "CYA0630-4R7M", "at": (251.460, 15.748)},
    "C105": {"part": "CAP-1608",     "at": (269.428, 18.796)},
}

def put_c105_back(parts):
    parts["C105"]["at"] = (249.428, 18.796)

result = negative_control(find_overlaps, GOOD, put_c105_back, ("C105", "L2"))
print(result)
if result != "検出した":
    raise SystemExit(1)
```

答え合わせの値は、検査とは別に手で出しておく。重なりは X 方向が 1.600mm、Y 方向が 0.652mm で、両方の軸で 0 より大きい。

## 数えるプログラムも試す

雛形を自分の検査に合わせたら、次の四つを順に渡し、**どれも「検出した」にならない**ことを見る。

1. 必ず例外を出す検査 → 検査が完了していない、または比較を始められない
2. 何も報告しない検査 → 見逃した
3. いつも目的の指摘を出す検査 → 比較を始められない
4. 不具合を入れた時にだけ、別の部品を報告する検査 → 見つけたか分からない

## コマンドの検査を包む時

- 終了コードを、指摘なし・指摘あり・完了していない、の三つに分ける。例: 0・1・2。
- 終了コードだけで検出と決めず、出力に目的の対象の名前があるかを見る。
- 読んだファイルの名前と件数を出させる。0 件しか読まなかった検査を、合格にしない。
