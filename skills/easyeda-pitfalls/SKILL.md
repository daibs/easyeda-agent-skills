---
name: easyeda-pitfalls
description: EasyEDA Pro（嘉立創EDA）をAPIや中継（ブリッジ）経由で操作して、部品の配置・配線・ビア・ベタ・削除・DRC・ガーバー出力をする時に、公式の easyeda-api スキルと一緒に必ず読む注意点集。タイムアウト後の部品の重複、消したはずの線、直らない未接続エラー、10分の1になった穴、変えていないのに小さくなったマスクの開口、別のページの読み取りなど、エラーが出ないまま設計が壊れる症状から対処を引ける。Use with easyeda-api whenever an agent edits, checks or exports an EasyEDA Pro PCB or schematic.
---

# EasyEDA Pro をプログラムから動かす時の注意点

EasyEDA Pro の API には、成功と返しながら頼んだ事と違う結果を残す動きがある。返り値ではなく、後から読み直した図形と、書き出した製造データで判断する。

- 記録した版: EasyEDA Pro 3.2.149、公式スキル easyeda-api v1.1.3、拡張 run-api-gateway v1.0.5（対象は EasyEDA 3.2 台）。拡張の v2（2026-12-18）には `/execute` が無く、コード片は書いてある送り方では送れない。版が違えば、同じ動きとは決めつけずに 1 個で試す。
- API の書き方と接続の仕方は公式スキルを読む。ここには、その上で気を付ける事だけがある。
- 番号 01〜23 は、本の付録Aの番号と同じ。

## 最初に覚える四つ

1. **タイムアウトは失敗ではない。** 返事を待つのをやめただけで、EasyEDA の中では処理が続いていることがある。同じ処理を出し直さず、今いくつあるかを数える（09）。
2. **書いた直後の読み取りを信じない。** 作成・削除と、その確認は、別の呼び出しに分ける。確認は ID ではなく、図形の全体か座標の範囲で行う（03・04・05・21）。
3. **寸法は、読んだ値をそのまま書き戻さない。** 読む値と書く値で単位の違う項目がある。寸法は全部、正しい値を明示して書く（01・02・12・13）。
4. **製造データまで見て終わりにする。** 画面や API の値が正しくても、書き出した穴や開口が違うことがある（11・12・13・22）。

## 作業の前

- [ ] ブリッジの `/health` は、`status` だけでなく `edaConnected` を見る。中継だけが正常で、EasyEDA がつながっていないことがある。
- [ ] 開いているプロジェクト名と、現在の文書の ID・種類が、目的の物かを確かめる。3D 表示が前にあると基板を読めない（08・10）。[S1](references/snippets.md#s1)
- [ ] プロジェクトを複製すると、ページや基板の UUID は同じまま残る。UUID だけで見分けず、プロジェクト名も確かめる。
- [ ] 変更前の線とビア（[S2](references/snippets.md#s2)）、部品（[S4](references/snippets.md#s4) の返り値の `all`）を読んで保存する。パッドの寸法も変えるなら、その値と、変更前の製造データも取っておく。
- [ ] 置く物の一覧（部品番号・座標・回転・面）を先に作る。数だけでなく、最終の状態を言えるようにする。
- [ ] 回転、穴、マスクを触るなら、寸法の分かっている 1 個で書く時と読む時の単位を確かめる（01・02・12）。

## 作業の途中

- [ ] 回路図では、ネットフラグをピンの真上に置かない。ピンから短い線を引き、その先に置く。[other-notes](references/other-notes.md)
- [ ] 1 回に処理する数を少なくする。回路図の部品 1 個の作成に 18.3 秒かかった記録がある。一つの返事が来るまで、次の書き込みを出さない。
- [ ] 毎回、読み直して「あるべき状態」との差だけを処理する。「前回 N 個作ったから残りは M 個」と計算しない（05・09）。
- [ ] 古い線と、使わなくなるビアを消す → どちらも残りが 0 と確かめる → ビアを置く → 線を引く、の順にする（17・20・21）。
- [ ] 部品を動かす・回す前に、つながる配線を外す。残すなら、動かした後に周辺を読み直す（07）。
- [ ] ネット名を変えたら、穴の寸法を明示して書き直す（13）。
- [ ] ページを切り替えたら、文書 ID が一致するまで読まない。一致しなければ、結果を出さずに止まる（10）。

## 作業の後

- [ ] 図形の全体を読み直し、最終の状態との違いを取る。重複、余分、不足をそれぞれ数える。
- [ ] DRC の指摘は箇所ごとに調べる。接続の指摘は、ガーバーと穴あけデータから銅をたどった結果と並べる。片方だけで決めない（16・20・23）。
- [ ] 製造データを書き出し、[scripts/board_checks.py](scripts/board_checks.py) で最小の穴径と穴の間隔を見る（13・18・22）。
- [ ] 変更前の製造データと、マスクも含む全部の層を比べる。触っていない層の違いは説明が付くまで追う（12・15）。
- [ ] パッドやフットプリントを変えたなら、保存 → EasyEDA を終了 → 開き直す → もう一度書き出す → 比較、まで通す（11）。
- [ ] 確かめていない事を、確かめた事と分けて報告する。
- [ ] 終わったら中継を止め、拡張の「外部インタラクションを許可」をオフに戻すよう、利用者に伝える。動いている間は、同じ PC のほかのプログラムや Web ページからの命令も受け取る。

## 症状から引く

| 症状 | 番号 |
|---|---|
| 回転角が約 1.57 や −1.57 と返る | [01](references/units-and-writes.md#01) |
| 同じ穴なのに、読み方で数字が 10 倍違う | [02](references/units-and-writes.md#02) |
| 消した物が、まだ取得できる | [03](references/readback.md#03) |
| 重なった線を全部消したのに、1 本残る | [04](references/readback.md#04) |
| 削除・作成したのに「変わっていない」と出る。削除が全部失敗と出る | [05](references/readback.md#05) |
| 線の本数が、引いた数より多い | [06](references/readback.md#06) |
| 部品を回したら、別々の信号がつながった | [07](references/readback.md#07) |
| 図形の一覧が、どの種類も全部取れない（null の map） | [08](references/context.md#08) |
| タイムアウトした。やり直したら部品が増えた | [09](references/context.md#09) |
| 検査の結果が、別のページの中身に見える | [10](references/context.md#10) |
| 開き直すと、直したパッドや穴が元に戻る | [11](references/context.md#11) |
| 触っていないソルダーマスクの開口が変わった | [12](references/units-and-writes.md#12) |
| ネット名を付けたピンの穴だけが小さい | [13](references/units-and-writes.md#13) |
| ベタの作り直しが例外で止まる | [14](references/context.md#14) |
| 比較しても、丸め誤差のような差しか出ない | [15](references/checks.md#15) |
| 新しいビアだけ、未接続が消えない | [16](references/checks.md#16) |
| ビアが線の端に無く、途中にある | [17](references/checks.md#17) |
| 同じネットの穴どうしが近すぎる | [18](references/checks.md#18) |
| 別のファイルを渡しても、結果が変わらない | [19](references/checks.md#19) |
| 四層基板で、接続エラーが大量に出る | [20](references/checks.md#20) |
| まとめて消したのに、線が残って短絡した | [21](references/readback.md#21) |
| 0.3mm の穴が、下限をわずかに割る | [22](references/units-and-writes.md#22) |
| 画像にするとつながって見えるのに、DRC は未接続と言う | [23](references/checks.md#23) |

表に無い症状は [references/other-notes.md](references/other-notes.md) を見る。回路図の ERC エラーが大量に出る、名前の違う線が合わさる、`setTimeout` が動かない、列挙の定数が見つからない、などがある。

## ファイル

- [references/units-and-writes.md](references/units-and-writes.md) — 単位と、部分的な書き込み（01・02・12・13・22）
- [references/readback.md](references/readback.md) — 読み直しと、線の合併・分割（03〜07・21）
- [references/context.md](references/context.md) — 文書、時間切れ、読み込み直し（08〜11・14）
- [references/checks.md](references/checks.md) — DRC と自作の検査（15〜20・23）
- [references/other-notes.md](references/other-notes.md) — 付録Aの 23 件以外の注意
- [references/snippets.md](references/snippets.md) — EasyEDA へ送るコード片（S1〜S7 と S1F）
- [scripts/board_checks.py](scripts/board_checks.py) — 製造データと、読み取った線・ビアの一覧の検査。追加のパッケージは要らない

検査の呼び方（references の中の `python board_checks.py` も、この場所の物を指す。長さは mm）:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/board_checks.py" min-drill --min 0.3 穴あけファイル.DRL
python "${CLAUDE_SKILL_DIR}/scripts/board_checks.py" hole-gap --min 0.3 穴あけファイル.DRL
python "${CLAUDE_SKILL_DIR}/scripts/board_checks.py" via-ends dump.json
python "${CLAUDE_SKILL_DIR}/scripts/board_checks.py" compare 前のフォルダー 後のフォルダー
```

`${CLAUDE_SKILL_DIR}` は、この SKILL.md のあるフォルダー。Claude Code が置き換える。置き換わっていなければ、その場所を自分で入れる。`python` が無ければ `python3` にする。終了コードは 0 が指摘なし、1 が指摘あり、2 が検査できなかった。

自作の検査を増やす時は、その検査が不具合を見つけられることを先に確かめる。やり方は `prove-check-can-fail` スキルにある。

設計を大きく変える操作（一括の削除、プロジェクトの切り替え、再起動）の前には、保存の状態と、何が変わるかを利用者に伝える。発注は、利用者が内容を確かめてから行う。
