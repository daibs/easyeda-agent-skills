# EasyEDA へ送るコード片

公式スキルの `/execute` に送る `code` の中身。先頭の大文字の定数だけを書き換える。長さは mil、角度は度。

- 使った API の名前は、公式スキル v1.1.3 の `references/` にある物だけ。
- **このままの形では、実物の EasyEDA で動かしていない。** 記録した動きをまねた偽の `eda` で試した。最初は、無くなっても困らない基板で 1 個だけ試す。
- コードの中に注釈を入れていない。公式スキルの指示に合わせた。
- 書き込みの後の確認は、必ず別の呼び出しで行う（05）。

| | 何をする | 書き込み |
|---|---|---|
| [S1](#s1) | 目的の文書が前に出たことを確かめる | なし（文書を開く） |
| [S2](#s2) | 線・ビア・部品に属さないパッドを全部読む | なし |
| [S3](#s3) | ID の物が本当にあるかを見る | なし |
| [S4](#s4) | 部品を数え、足りない分だけ置く | 選べる |
| [S5](#s5) | 範囲の中の線を数え、消す | 選べる |
| [S6](#s6) | 貫通パッドを、全部の寸法を明示して変える | あり |
| [S7](#s7) | ネットを変え、同時に穴を書き直す | あり |

<a id="s1"></a>
## S1 文書が切り替わるまで待つ（08・10）

`ok` が `true` でなければ、後の読み書きをしない。ほかのコード片の先頭にも、同じ確認を付けるとよい。`KIND` は基板 3、回路図のページ 1、フットプリント 4。

```js
const WANT = "文書のUUID";
const KIND = 3;
const now = async () => await eda.dmt_SelectControl.getCurrentDocumentInfo();
const right = (d) => !!d && d.uuid === WANT && d.documentType === KIND;
let doc = await now();
for (let i = 0; i < 5 && !right(doc); i++) {
  await eda.dmt_EditorControl.openDocument(WANT);
  doc = await now();
}
return { ok: right(doc), want: WANT, got: doc || null };
```

`ok: false` なら、少し時間を空けてもう一度送る。コードの中で `setTimeout` を使って待たない。

<a id="s2"></a>
## S2 銅を全部読む（05・06・14・17）

返ってきた物をファイルに保存する。変更前と変更後の比較にも、`board_checks.py via-ends` にも使う。

```js
const WANT = "基板のUUID";
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!doc || doc.uuid !== WANT || doc.documentType !== 3) return { ok: false, got: doc || null };
const lines = (await eda.pcb_PrimitiveLine.getAll()).map((l) => ({
  id: l.getState_PrimitiveId(), net: l.getState_Net(), layer: l.getState_Layer(),
  x1: l.getState_StartX(), y1: l.getState_StartY(),
  x2: l.getState_EndX(), y2: l.getState_EndY(), w: l.getState_LineWidth()
}));
const vias = (await eda.pcb_PrimitiveVia.getAll()).map((v) => ({
  id: v.getState_PrimitiveId(), net: v.getState_Net(),
  x: v.getState_X(), y: v.getState_Y(),
  hole: v.getState_HoleDiameter(), dia: v.getState_Diameter()
}));
const parts = (await eda.pcb_PrimitiveComponent.getAll()).map((c) => c.getState_PrimitiveId());
const pads = await eda.pcb_PrimitivePad.getAll();
const freePads = pads.filter((p) => !parts.some((id) => p.getState_PrimitiveId().startsWith(id))).map((p) => ({
  id: p.getState_PrimitiveId(), number: p.getState_PadNumber(),
  x: p.getState_X(), y: p.getState_Y(), net: p.getState_Net() || ""
}));
const broken = lines.filter((l) => ![l.x1, l.y1, l.x2, l.y2].every(Number.isFinite)).length
  + vias.filter((v) => ![v.x, v.y].every(Number.isFinite)).length;
return { ok: broken === 0, doc: doc.uuid, broken,
  counts: { lines: lines.length, vias: vias.length, freePads: freePads.length }, lines, vias, freePads };
```

`freePads` は、部品のパッドの ID が「部品の ID ＋ 続き」の形であることを使って分けている（この版の記録）。部品のパッドまで大量に入っていたら、その前提が違う。消す前に、1 個ずつ場所を確かめる。

<a id="s3"></a>
## S3 本当に残っているか（03）

```js
const IDS = ["線のID"];
const alive = [];
for (const id of IDS) {
  const l = await eda.pcb_PrimitiveLine.get(id);
  if (l && Number.isFinite(l.getState_StartX())) alive.push(id);
}
return { asked: IDS.length, alive };
```

`alive` が 0 件でも、銅が無いとは言えない。別の ID で残ることがある（04）。S5 で範囲を見る。

<a id="s4"></a>
## S4 数えてから、足りない分だけ置く（09）

最初は `WRITE = false` で送り、数えるだけにする。時間切れの後は、時間を空けて数え直し、数が動かなくなってから `true` にする。`remaining` が 0 になるまで、返事を待って 1 回ずつ送る。

```js
const PCB = "基板のUUID";
const WRITE = false;
const MAX = 5;
const DEVICE = { libraryUuid: "ライブラリのUUID", uuid: "デバイスのUUID" };
const WANT = [{ designator: "C42", layer: 1, x: 1000, y: 500, rotation: 0 }];
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!doc || doc.uuid !== PCB || doc.documentType !== 3) return { ok: false, got: doc || null };
const all = (await eda.pcb_PrimitiveComponent.getAll()).map((c) => ({
  id: c.getState_PrimitiveId(), designator: c.getState_Designator() || "",
  layer: c.getState_Layer(), x: c.getState_X(), y: c.getState_Y(), rotation: c.getState_Rotation()
}));
const spot = (c) => [c.layer, Math.round(c.x), Math.round(c.y)].join("/");
const group = (key) => {
  const m = {};
  for (const c of all) (m[key(c)] = m[key(c)] || []).push(c);
  return m;
};
const byName = group((c) => c.designator);
const bySpot = group(spot);
const same = (c, w) => c.layer === w.layer && Math.abs(c.x - w.x) < 1 && Math.abs(c.y - w.y) < 1
  && (((c.rotation - w.rotation) % 360) + 360) % 360 < 0.01;
const report = {
  ok: true, total: all.length,
  unnamed: byName[""] || [],
  duplicateNames: Object.keys(byName).filter((n) => n && byName[n].length > 1),
  stackedAt: Object.keys(bySpot).filter((s) => bySpot[s].length > 1),
  wrongPlace: WANT.filter((w) => (byName[w.designator] || []).some((c) => !same(c, w))).map((w) => w.designator),
  occupied: WANT.filter((w) => (bySpot[spot(w)] || []).some((c) => c.designator !== w.designator)).map((w) => w.designator)
};
const missing = WANT.filter((w) => !byName[w.designator]);
report.missing = missing.map((w) => w.designator);
report.clean = !report.unnamed.length && !report.duplicateNames.length && !report.stackedAt.length
  && !report.wrongPlace.length && !report.occupied.length;
if (!WRITE || !report.clean) return report;
const placed = [];
for (const w of missing.slice(0, MAX)) {
  const c = await eda.pcb_PrimitiveComponent.create(DEVICE, w.layer, w.x, w.y, w.rotation);
  const id = c && c.getState_PrimitiveId();
  if (!id) return Object.assign(report, { ok: false, placed, failedAt: w.designator });
  await eda.pcb_PrimitiveComponent.modify(id, { designator: w.designator });
  placed.push({ designator: w.designator, id });
}
return Object.assign(report, { placed, remaining: missing.length - placed.length });
```

`clean` が `false` なら、`WRITE = true` でも何も置かない。`unnamed` と `occupied` は、作った後、名前を付ける前に止まった部品かもしれない。`occupied` には、前から別の部品がある場合も入る。`rotation` の読み戻しが書いた値と違う部品は `wrongPlace` に出るので、最初の 1 個で確かめる。

回路図の部品を数える時は `eda.sch_PrimitiveComponent.getAll()` を使い、文書の種類は 1 にする。`getState_Layer()` は無いので外す。置く時の引数も違うので、公式スキルの `SCH_PrimitiveComponent` を見る。

<a id="s5"></a>
## S5 範囲の線を数えて消す（04・21）

`WRITE = false` で数え、消してよい線だけかを見る。`true` で消し、**次の呼び出しで `false` に戻して**数え直す。続けて 2 回、0 本になるまで新しい線を引かない。

```js
const PCB = "基板のUUID";
const WRITE = false;
const NET = "+5V";
const LAYER = 1;
const BOX = { left: 0, right: 1000, bottom: 0, top: 200 };
const KEEP = [];
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!doc || doc.uuid !== PCB || doc.documentType !== 3) return { ok: false, got: doc || null };
const hits = (await eda.pcb_PrimitiveLine.getAll()).map((l) => ({
  id: l.getState_PrimitiveId(), net: l.getState_Net(), layer: l.getState_Layer(),
  x1: l.getState_StartX(), y1: l.getState_StartY(), x2: l.getState_EndX(), y2: l.getState_EndY()
})).filter((l) => l.net === NET && l.layer === LAYER && !KEEP.includes(l.id)
  && Math.max(l.x1, l.x2) >= BOX.left && Math.min(l.x1, l.x2) <= BOX.right
  && Math.max(l.y1, l.y2) >= BOX.bottom && Math.min(l.y1, l.y2) <= BOX.top);
if (WRITE && hits.length) await eda.pcb_PrimitiveLine.delete(hits.map((l) => l.id));
return { ok: true, found: hits.length, deleteRequested: WRITE ? hits.length : 0, hits };
```

範囲は、線を囲む四角形で見ている。斜めの線や、範囲の外へ長く伸びる線も入る。消す前に `hits` の端点を見る。残す線は `KEEP` に入れる。

<a id="s6"></a>
## S6 貫通パッドを、寸法を省かずに変える（02・12）

フットプリントの編集画面（文書の種類 4）のパッドに使う。配置済みの部品のパッドには使わない（11）。値は変更前の設計から mil で書き、`getState_...` の戻り値を写さない。

```js
const FOOTPRINT = "フットプリントのUUID";
const ID = "パッドのID";
const SPEC = {
  x: 0, y: 0, rotation: 0,
  pad: ["ELLIPSE", 64, 64],
  hole: ["ROUND", 40], holeOffsetX: 0, holeOffsetY: 0, holeRotation: 0,
  solderMaskAndPasteMaskExpansion: { topSolderMask: 2, bottomSolderMask: 2, topPasteMask: 0, bottomPasteMask: 0 }
};
const NEED = ["x", "y", "rotation", "pad", "hole", "holeOffsetX", "holeOffsetY", "holeRotation", "solderMaskAndPasteMaskExpansion"];
const lacking = NEED.filter((k) => SPEC[k] === undefined || SPEC[k] === null);
if (lacking.length) return { ok: false, lacking };
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!doc || doc.uuid !== FOOTPRINT || doc.documentType !== 4) return { ok: false, got: doc || null };
const before = await eda.pcb_PrimitivePad.get(ID);
if (!before || !Number.isFinite(before.getState_X())) return { ok: false, reason: "pad not found" };
const special = before.getState_SpecialPad();
const heat = before.getState_HeatWelding();
if ((special && special.length) || heat) return { ok: false, reason: "specialPad or heatWelding needs explicit values", special, heat };
await eda.pcb_PrimitivePad.modify(ID, SPEC);
return { ok: true, next: "read back in another call, save, restart, export, compare all layers" };
```

層ごとに形の違うパッドや、ベタとの接続の設定を持つパッドでは、止まるようにしてある。その寸法も `SPEC` に足し、その行を外す。

<a id="s7"></a>
## S7 ネットを変えて、穴も書き直す（13）

`HOLES` に、変えるピンの穴を全部 mil で書く。書いていないピンでは止まる。

```js
const PCB = "基板のUUID";
const COMPONENT = "部品のID";
const NETS = { "1": "GND", "2": "+5V" };
const HOLES = { "1": ["ROUND", 40], "2": ["ROUND", 40] };
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (!doc || doc.uuid !== PCB || doc.documentType !== 3) return { ok: false, got: doc || null };
const pins = (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(COMPONENT)) || [];
const targets = pins.filter((p) => NETS[p.getState_PadNumber()] !== undefined);
const found = targets.map((p) => p.getState_PadNumber());
const absent = Object.keys(NETS).filter((n) => !found.includes(n));
const noHole = found.filter((n) => !HOLES[n]);
if (absent.length || noHole.length) return { ok: false, absent, noHole };
for (const p of targets) {
  const a = p.toAsync();
  a.setState_Net(NETS[p.getState_PadNumber()]);
  a.setState_Hole(HOLES[p.getState_PadNumber()]);
  await a.done();
}
return { ok: true, changed: found, next: "export and run board_checks.py min-drill" };
```

穴の無い表面実装のパッドには使わない。`setState_Hole()` を呼ばずにネットだけを変え、書き出したデータで確かめる。
