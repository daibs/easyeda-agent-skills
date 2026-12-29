# easyeda-agent-skills

EasyEDA Pro（嘉立創EDA）を Claude Code などのエージェントから操作して、基板を設計する時に使う Skill（スキル）です。本『光る棒と、見えない棒。』の Web 付録を兼ねています。

EasyEDA の API は、成功と返しながら、頼んだ事と違う結果を残すことがあります。時間切れの後に部品が二重になる、消した線が別の ID で残る、触っていないソルダーマスクの開口が小さくなる、などです。著者が基板を作る間に出会った 23 件の症状と対処を、エージェントが先に読める形にしました。23 件には、自作の検査の間違いも入っています。

非公式のリポジトリです。EasyEDA の提供元とは関係がありません。公式スキル（easyeda-api）と**一緒に**使う物で、置き換える物ではありません。

*Unofficial notes, in Japanese, on driving EasyEDA Pro 3.2.149 from coding agents. Not affiliated with or endorsed by EasyEDA.*

**本を読んで来た人へ：[正誤表](book/errata.md)と、[刷った後に分かったこと](book/after-printing.md)（5分）があります。**

## 入っている物

| 場所 | 中身 | 本との対応 |
|---|---|---|
| [skills/easyeda-pitfalls](skills/easyeda-pitfalls/SKILL.md) | EasyEDA を操作する時の注意点。症状から引く表、コード片、製造データの検査 | 付録A |
| [skills/prove-check-can-fail](skills/prove-check-can-fail/SKILL.md) | 検査が本当に不具合を見つけられるかを、わざと元に戻して確かめる手順。基板以外にも使える | 付録B |
| [book/errata.md](book/errata.md) | 本の正誤表 | 全体 |
| [book/after-printing.md](book/after-printing.md) | 刷った後に分かったこと。64LEDの文字を綺麗に見せる方法、二重像の補正、次のLEDの候補 | 第2章・第10章 |

## 対象の版

次の版での記録です。ほかの版でも同じ動きになるかは分かりません。

| 道具 | 版 |
|---|---|
| EasyEDA Pro | 3.2.149 |
| EasyEDA 公式スキル（easyeda-api） | v1.1.3 |
| 中継用の拡張（run-api-gateway） | v1.0.5 |

**2026年12月18日に、拡張の新しい版（v2）が出ました。easyeda-pitfalls のコード片は、書いてある送り方では v2 に送れません。** v2 はつなぎ方が変わり、公式スキル easyeda-api の `/execute` を使わなくなったためです。下の「入れ方」の版を入れてください。v2 での動きは確かめていません。症状と対処の説明は、v2 でも調べる時の手がかりになります。

**これから始める人は、先に[公式の案内（英語）](https://prodocs.easyeda.com/en/api/guide/cli.html)を見てください。** EasyEDA の公式がいま勧めている、AI から操作する方法は、4 系（4.1.70 以降）のデスクトップ版に入っているコマンドラインの道具（CLI）です（2026年12月27日に確認）。このリポジトリは、本を作った時の方法の記録で、CLI では試していません。下の「入れ方」で古い版を入れるのは、本と同じ環境を作りたい時だけにしてください。

## 入れ方

### 先に入れる物

`prove-check-can-fail` だけを使うなら、この節は要りません。

1. **EasyEDA Pro の 3.2 台**（デスクトップ版）。記録した版は 3.2.149 です。今の最新は 4 系ですが、下の拡張 v1.0.5 は 3.2 台が対象です。3.2 台は、最初に開いた時にアクティベーションを求められることがあります。Windows では、版を指定して入れられます。

   ```powershell
   winget install --id JLC.EasyEDA.Pro --exact --version 3.2.149
   ```

   すでに 4 系が入っていると、上のコマンドでは入れ替わりません（winget は、今より古い版を入れずに終わります）。プロジェクトの写しを取り、4 系をアンインストールしてから実行してください。4 系で保存したプロジェクトを 3.2 台で開けるかは確かめていません。macOS と Linux で 3.2 台を入れる方法も確かめていません。
2. **Node.js 18 以上**。
3. **公式スキル easyeda-api**。[v1.1.105 のページ](https://github.com/easyeda/easyeda-api-skill/releases/tag/v1.1.105)から `easyeda-api-skill.zip` を取り、展開した `easyeda-api` フォルダーを `~/.claude/skills/`（Windows では `%USERPROFILE%\.claude\skills\`）に置きます。その中で一度 `npm install` を実行します。記録した v1.1.3 は配布ページに無く、`/execute` の説明とスクリプトが入った版では v1.1.105 が最新です。この組み合わせは試していません。2026年12月25日から出ている v2 系（29日の時点で v2.0.1〜v2.0.3）には、どちらも入っていないので使えません。「Latest（最新版）」ではなく、上の v1.1.105 のページから取ってください。
4. **拡張 run-api-gateway の v1 系**。[v1.0.5 のページ](https://github.com/easyeda/eext-run-api-gateway/releases/tag/v1.0.5)から `run-api-gateway_v1.0.5_global.eext`（中国版の EasyEDA なら `_zh-cn`）を取ります。EasyEDA の「高度（Advanced）」→「拡張機能マネージャ（Extension Manager）」→「インポート」で入れます。拡張の広場から入れると、違う版が入ることがあります。
5. 拡張の設定（Configuration）で **「外部インタラクションを許可（Allow External Interaction）」と「トップメニューに表示（Show in Top Menu）」の二つをオン**にします。一つ目がオフだと、つながりません。二つ目がオフだと、下の 6 で使うメニューが出ません。自動更新はオフにします。使い終わったら、「外部インタラクションを許可」をオフに戻します（下の「使う時の注意」）。
6. Claude に「easyeda-api で EasyEDA につないで」と頼みます。`edaConnected` が `true` になれば準備完了です。ならなければ、EasyEDA のメニュー「API Gateway」→「Reconnect」を押します。メニューが出ていないときや、Reconnect を押してもつながらないときは、EasyEDA を起動し直します。

### このリポジトリのスキルを入れる

スキルは、`SKILL.md` の入ったフォルダーごと、決まった場所に置きます。

| 使う範囲 | 置き場所 |
|---|---|
| 自分の全部のプロジェクト | `~/.claude/skills/`（Windows では `%USERPROFILE%\.claude\skills\`） |
| 一つのプロジェクトだけ | そのプロジェクトの `.claude/skills/` |

`git` が無ければ、GitHub の緑のボタン「Code」→「Download ZIP」で取って展開します。`easyeda-agent-skills-main` というフォルダーができます（中に同じ名前のフォルダーがもう一つできることがあります）。その中の `skills` にある二つのフォルダーを、上の表の置き場所へコピーしてください。この場合、下のコマンドは要りません。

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

`scripts/board_checks.py` を使うには Python 3.8 以降が要ります。追加のパッケージは要りません。macOS と Linux では、下の例の `python` を `python3` に読み替えてください。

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

PowerShell では `*.DRL` が展開されないので、`(Get-ChildItem gerber\*.DRL).FullName` と書きます。0.3 は例です。発注する工場の下限に合わせてください。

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

番号の付いた項目の「行動」と「確かめ方」には、本に書ききれなかった製作の記録も足してあります。本の項目と結び付かない補足は [other-notes.md](skills/easyeda-pitfalls/references/other-notes.md) と [more-traps.md](skills/prove-check-can-fail/references/more-traps.md) に分けてあります。

## 使う時の注意

- **エージェントは設計を本当に変えます。** 始める前にプロジェクトの写しを取り、最初は無くなっても困らない基板で試してください。
- 部品や線を作る・変える・消す関数の多くは、公式の説明（v1.1.3）で試用版（BETA）とされ、本番では使わないようにと書かれています。
- **使う時だけ、つないでください。** 公式スキルの中継（v1.1.3 と v1.1.105）には、だれからの命令かを確かめる仕組みがありません。動いている間は、同じ PC のほかのプログラムや、ブラウザーで開いた Web ページからの命令も受け取る作りです。終わったら中継を止め、「外部インタラクションを許可」もオフに戻してください。
- コード片（S1〜S7 と S1F）は、記録した動きをまねた偽の環境で試した物です。この形のまま、実物の EasyEDA では動かしていません。
- 原因が分かっていない物、推測の物は、そう書いてあります。
- スキルを読ませても、間違いが無くなるわけではありません。発注の前には、製造データと工場の確認図を自分の目で見てください。
- 現状のままの提供です。動作の保証と、個別のサポートはありません。
- 誤りを見つけたら、Issues に書いてもらえると助かります。すべてに返事ができるとは限りません。EasyEDA の版も書いてください。

## 本について

『光る棒と、見えない棒。』（サークル Hibernation、2026年12月30日発行、コミックマーケット109）。手で振ると文字が浮かぶ棒を、Claude と一緒に設計した記録が入っています。スキルは「残像ディスプレイ製作記」の付録A・付録Bに対応します。

## ライセンス

[MIT License](LICENSE) です。コードにも文章にも同じ条件が付きます。著作権の表示を残せば、変えて使うことも、配ることもできます。本そのものは、この条件に入りません。
