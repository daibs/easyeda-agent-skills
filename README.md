# easyeda-agent-skills

EasyEDA Pro（嘉立創EDA）を Claude Code などのエージェントから操作して、基板を設計する時に使う Skill（スキル）です。本『光る棒と、見えない棒。』の Web 付録を兼ねています。

EasyEDA の API は、成功と返しながら、頼んだ事と違う結果を残すことがあります。時間切れの後に部品が二重になる、消した線が別の ID で残る、触っていない開口が 10 分の 1 になる、などです。踏んだ 23 件の症状と対処を、エージェントが先に読める形にしました。

非公式のリポジトリです。EasyEDA の提供元とは関係がありません。公式スキル（easyeda-api）と**一緒に**使う物で、置き換える物ではありません。

## 入っている物

| 場所 | 中身 | 本との対応 |
|---|---|---|
| [skills/easyeda-pitfalls](skills/easyeda-pitfalls/SKILL.md) | EasyEDA を操作する時の注意点。症状から引く表、コード片、製造データの検査 | 付録A |
| [skills/prove-check-can-fail](skills/prove-check-can-fail/SKILL.md) | 検査が本当に不具合を見つけられるかを、わざと元に戻して確かめる手順。基板以外にも使える | 付録B |
| [book/errata.md](book/errata.md) | 本の正誤表 | 全体 |

## 対象の版

次の版での記録です。ほかの版でも同じ動きになるかは分かりません。

| 道具 | 版 |
|---|---|
| EasyEDA Pro | 3.2.149 |
| EasyEDA 公式スキル（easyeda-api） | v1.1.3 |
| 中継用の拡張（run-api-gateway） | v1.0.5 |

## 入れ方

スキルは、`SKILL.md` の入ったフォルダーごと、決まった場所に置きます。

| 使う範囲 | 置き場所 |
|---|---|
| 自分の全部のプロジェクト | `~/.claude/skills/`（Windows では `%USERPROFILE%\.claude\skills\`） |
| 一つのプロジェクトだけ | そのプロジェクトの `.claude/skills/` |

先に、EasyEDA の公式スキル `easyeda-api` と、EasyEDA 側の拡張 [run-api-gateway](https://jlc-ext.com/item/oshwhub/run-api-gateway) を入れてください。`prove-check-can-fail` だけを使うなら、どちらも要りません。

macOS・Linux:

```bash
git clone https://github.com/daibs/easyeda-agent-skills.git
mkdir -p ~/.claude/skills
cp -r easyeda-agent-skills/skills/* ~/.claude/skills/
```

Windows（PowerShell）:

```powershell
git clone https://github.com/daibs/easyeda-agent-skills.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse -Force easyeda-agent-skills\skills\* "$env:USERPROFILE\.claude\skills\"
```

同じ名前のスキルがすでにあると、上書きされます。一つのプロジェクトだけで使うなら、コピー先をそのプロジェクトの `.claude/skills/` に変えます。

`/easyeda-pitfalls` が候補に出れば入っています。開いているセッションにも、そのまま反映されます。出なければ `/reload-skills` を実行するか、Claude Code を開き直してください。`/easyeda-pitfalls` と打つと直接読み込めます。作業の内容から Claude が自分で読むこともありますが、大事な作業の前は名前を出して頼むほうが確実です。

`scripts/board_checks.py` を使うには Python 3.8 以降が要ります。追加のパッケージは要りません。

## 使い方の例

```text
easyeda-api と easyeda-pitfalls を読んでから、LED とコンデンサーを 64 個ずつ置いて。
返事が来なかったら、もう一度置く前に、今いくつあるか数えて。
```

```text
DRC が、新しく置いたビアだけ未接続と言う。easyeda-pitfalls を見て、
何を調べるかを先に出して。まだ設計は変えないで。
```

```text
部品の重なりを調べる検査を書いた。prove-check-can-fail の手順で、
この検査が本当に重なりを見つけられるかを確かめて。
```

書き出した製造データだけを調べることもできます。ガーバーの zip は先に展開します。

```bash
python skills/easyeda-pitfalls/scripts/board_checks.py min-drill --min 0.3 gerber/*.DRL
python skills/easyeda-pitfalls/scripts/board_checks.py hole-gap --min 0.3 gerber/*.DRL
python skills/easyeda-pitfalls/scripts/board_checks.py compare 前のフォルダー 後のフォルダー
```

PowerShell では `*.DRL` が展開されないので、ファイル名を並べて書きます。0.3 は例です。発注する工場の下限に合わせてください。

## 本の付録との対応

付録A（116〜123ページ）の番号は、スキルの中の番号と同じです。付録Bは 124〜128ページです。

| 付録A | 症状 | スキルの中の場所 |
|---|---|---|
| 01 | 90度回したのに、約1.57と返る | [単位と書き込み](skills/easyeda-pitfalls/references/units-and-writes.md#01) |
| 02 | 同じ穴を読んだのに数字が10倍違う | [単位と書き込み](skills/easyeda-pitfalls/references/units-and-writes.md#02) |
| 03 | 消したものがまだ取得できる | [読み直し](skills/easyeda-pitfalls/references/readback.md#03) |
| 04 | 二本とも消したのに線が一本残る | [読み直し](skills/easyeda-pitfalls/references/readback.md#04) |
| 05 | 削除した71件が全部失敗になる | [読み直し](skills/easyeda-pitfalls/references/readback.md#05) |
| 06 | 線が途中で二本になる | [読み直し](skills/easyeda-pitfalls/references/readback.md#06) |
| 07 | 部品を回したら、両端がつながった | [読み直し](skills/easyeda-pitfalls/references/readback.md#07) |
| 08 | 急に図形の一覧が全部取れなくなる | [文書と時間切れ](skills/easyeda-pitfalls/references/context.md#08) |
| 09 | タイムアウトしたのに部品が増える | [文書と時間切れ](skills/easyeda-pitfalls/references/context.md#09) |
| 10 | 違うページを検査してしまう | [文書と時間切れ](skills/easyeda-pitfalls/references/context.md#10) |
| 11 | 開き直すとLEDの穴が元に戻る | [文書と時間切れ](skills/easyeda-pitfalls/references/context.md#11) |
| 12 | 変更していない開口が小さくなる | [単位と書き込み](skills/easyeda-pitfalls/references/units-and-writes.md#12) |
| 13 | 信号の名前を付けたら穴が小さくなる | [単位と書き込み](skills/easyeda-pitfalls/references/units-and-writes.md#13) |
| 14 | ベタが一枚も作れない | [文書と時間切れ](skills/easyeda-pitfalls/references/context.md#14) |
| 15 | 何度比べても丸め誤差しか出ない | [検査](skills/easyeda-pitfalls/references/checks.md#15) |
| 16 | 新しいビアだけ未接続が残る | [検査](skills/easyeda-pitfalls/references/checks.md#16) |
| 17 | 線の端に置いたはずのビアが途中にある | [検査](skills/easyeda-pitfalls/references/checks.md#17) |
| 18 | 同じ信号の穴が近すぎる | [検査](skills/easyeda-pitfalls/references/checks.md#18) |
| 19 | 別のデータを渡しても結果が変わらない | [検査](skills/easyeda-pitfalls/references/checks.md#19) |
| 20 | 四層基板で接続エラーが153件 | [検査](skills/easyeda-pitfalls/references/checks.md#20) |
| 21 | まとめて消したはずの線が67本残る | [読み直し](skills/easyeda-pitfalls/references/readback.md#21) |
| 22 | 0.3mmの穴が下限を割る | [単位と書き込み](skills/easyeda-pitfalls/references/units-and-writes.md#22) |
| 23 | 画像にしたら、切れているところが埋まる | [検査](skills/easyeda-pitfalls/references/checks.md#23) |

| 付録B | スキルの中の場所 |
|---|---|
| テスタの棒を二本くっつける | [prove-check-can-fail](skills/prove-check-can-fail/SKILL.md) の冒頭と「手順」 |
| C105を戻して何を確かめるか | 同「どこから入れるか」、[雛形](skills/prove-check-can-fail/references/harness.md) |
| 同じ「失敗」でも困るもの | 同「「失敗」を五つに分ける」 |
| 古い図面と、新しい検査 | 同「不具合の材料」「試験そのものを疑う」 |
| もう一度、0mA | 同「何もしない物が合格しないか」「同じ症状でも、同じ原因とは限らない」 |

付録に無い補足は [other-notes.md](skills/easyeda-pitfalls/references/other-notes.md) と [more-traps.md](skills/prove-check-can-fail/references/more-traps.md) に分けてあります。

## 使う時の注意

- **エージェントは設計を本当に変えます。** 始める前にプロジェクトの写しを取り、最初は無くなっても困らない基板で試してください。
- コード片 S1〜S7 は、記録した動きをまねた偽の環境で試した物です。この形のまま、実物の EasyEDA では動かしていません。
- 原因が分かっていない物、推測の物は、そう書いてあります。
- スキルを読ませても、間違いが無くなるわけではありません。発注の前には、製造データと工場の確認図を自分の目で見てください。
- 現状のままの提供です。動作の保証と、個別のサポートはありません。
- 誤りを見つけたら、Issues に書いてもらえると助かります。すべてに返事ができるとは限りません。EasyEDA の版も書いてください。

## 本について

『光る棒と、見えない棒。』（サークル Hibernation、2026年12月30日発行、コミックマーケット109）。手で振ると文字が浮かぶ棒を、Claude と一緒に設計した記録が入っています。スキルは「残像ディスプレイ製作記」の付録A・付録Bに対応します。

## ライセンス

準備中です。公開の前に、ここに書きます。
