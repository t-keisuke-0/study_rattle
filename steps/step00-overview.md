# Step 0：Rattle とは？ テストと形式検証の違い

> 🎯 **このステップのゴール**
> - 通常のテスト（単体テスト等）と **形式検証（Formal Verification）** の決定的な違いを説明できる
> - Rattle を構成する 3 大コンポーネント（`rattle/`・`antt/`・`x86-model/`）の役割分担を把握する
> - Rattle が「AI 時代のシステム言語」として設計された背景と、研究プレビュー（Research Preview）ゆえの制約を知る

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | 形式検証（Formal Verification） | プログラムが仕様を満たすことを、数学的証明で静的に検証する手法 |
> | 仕様（Specification / spec） | プログラムが満たすべき振る舞い（What）の数学的定義 |
> | 証明支援系（Proof Assistant） | 仕様と証明を記述し、論理的飛躍がないかを機械検証するツール（Rattle では AnTT） |
> | 形式モデル（Formal Model） | CPU 命令や OS の振る舞いを数式として厳密に定義したもの |
> | 信頼ベース（Trusted Computing Base / TCB） | 検証の土台として「正しいと仮定する」必要がある最小限の範囲 |
> | 研究プレビュー（Research Preview） | 研究目的の公開版。セキュリティ監査未実施・本番利用非推奨 |

---

## 1. テストの限界と「形式検証（Formal Verification）」

通常の開発では、単体テスト（Unit Test）や結合テスト（Integration Test）によってコードの正しさを確認します。
たとえば `add(a, b)` をテストする場合、代表的な入力をいくつか選んで期待値と比較します。

- `add(1, 2) == 3` → OK
- `add(0, 5) == 5` → OK
- `add(100, 20) == 120` → OK

しかし入力空間はすぐに爆発します。`u8`（0〜255 の符号なし 8 ビット整数）2 つでも `256 × 256 = 65,536` 通り、`u64` なら現実的な時間での全件テストは不可能です。ファジングやプロパティベーステストを使っても、探索できるのはあくまで入力空間のごく一部の「点」にすぎません。

これに対し、**形式検証（Formal Verification）** は入力を 1 件ずつ試すのではなく、数学的証明によって**条件を満たすすべての入力（「面」）**について仕様準拠を一度に検証します。
「2 つの偶数の和は必ず偶数になる」ことを、具体的な数値で試す代わりに `2m + 2n = 2(m + n)` と 1 行で全整数について証明する発想と同じです。

Rattle はこの仕組みを言語・コンパイラ・バックエンドに組み込み、**コンパイル時に証明が通らないコードはそもそもビルドできない**設計になっています。

![これまでのテストとRattleの形式検証の流れ](../assets/step00-test-vs-formal.svg)

---

## 2. なぜ Anthropic は Rattle を作ったのか？

Anthropic は公式 [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L14) で、Rattle を開発した動機を次のように述べています。

> **AI（LLM）がコードの大部分を書く時代には、プログラムが正しく安全に動くようにするために、形式検証が欠かせなくなると考えています。**
>
> 原文（[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L14)）：*"We believe formal verification of programs is a critical technology for enabling the correct and secure development of software when LLMs write most code."*

LLM（Large Language Model / 大規模言語モデル）や AI エージェントは、SIMD 命令や生ポインタ演算を駆使した高速で複雑な実装を大量に生成できます。人間がそれを 1 行ずつ目視レビューしてバグや未定義動作を見抜くのは、もはやスケールしません。

そこで Rattle が目指すのが、人間・AI・機械検証による次の役割分担です。

| 担当 | 役割 |
| :--- | :--- |
| **人間** | 短い **仕様（Specification）** と関数の **契約（Contract：`requires` / `ensures`）** のレビューに集中する |
| **AI エージェント（AI Agent）** | 高速で複雑な実装コードと、それを裏付ける **証明（Proof）** を生成する |
| **Rattle + AnTT** | 実装が仕様と契約を満たすかを機械的に検証する（※信頼ベース前提。詳細は下を参照） |

<details>
<summary>もっと詳しく（読み飛ばして OK）：前提条件と信頼ベース</summary>

- Rattle は研究プレビュー（Research Preview）であり、検証の土台として「正しいと仮定する」部分（**信頼ベース / Trusted Computing Base, TCB**）が存在します。たとえば証明チェッカー AnTT 自身やソース→MIR 変換（フロントエンド）には現時点で未検証の部分があります。詳細は [Step 7](./step07-x86-and-workflow.md) で扱います。
- ここでいう「高速で複雑な実装」の代表例が、SIMD（Single Instruction, Multiple Data：1 命令で複数データを並列演算する CPU 命令）や生ポインタ演算（Pointer Arithmetic）を含む低レイヤコードです。

</details>

公式リポジトリの [`rattle/examples/`](https://github.com/anthropics/rattle/tree/main/rattle/examples)（手元に clone した場合は `vendor/rattle/rattle/examples/`）には、このアプローチで構築されたデモが公開されています（[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L46-L48) より）。

- **検証済み `zlib`**：予備ベンチマークで最速クラスの未検証ライブラリ `libdeflate` より約 1.5 倍高速にファイル展開でき、3 つの実装が共通の 500 行仕様を満たすことを証明（インライン AVX-512 アセンブリ含む）。
  - 原文：*"A verified zlib that decompresses whole files about 1.5x as fast as libdeflate, the fastest unverified library in our preliminary benchmark. Three implementations meet the same 500-line specification, and even the inline AVX-512 assembly is proved."*
- **検証済みレイトレーサー（Ray Tracer）**：実数上のレンダリング方程式（Rendering Equation）から浮動小数点（Floating Point）・SIMD・マルチスレッド（Threads）まで一貫して証明。
  - 原文：*"A verified ray tracer, proved from the physics over real numbers down to floating point, SIMD and threads."*
- **検証済み式コンパイラ（`exprc`）**：仕様はシンプルなインタプリタ（Interpreter）のみで、「出力した x86 バイナリを Linux で実行した結果がインタプリタの返り値と一致する」という 1 行の定理（Theorem）を証明。
  - 原文：*"Its specification is just an interpreter, and its theorem is one line: when Linux loads and runs the bytes it emits, they print what the interpreter returns."*

---

## 3. Rattle を構成する 3 大コンポーネント

公式リポジトリ（[`anthropics/rattle`](https://github.com/anthropics/rattle/blob/main/README.md)／手元では `vendor/rattle/`）は、大きく 3 つのディレクトリで構成されています。

![Rattle を構成する 3 大コンポーネント](../assets/step00-three-parts.svg)

1. **`rattle/`（Rattle 言語本体・コンパイラ・標準ライブラリ）**
   - Rust に近い構文・型システムを持つシステムプログラミング言語（Systems Programming Language）です。
   - **3 つの設計目標（公式 [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L10-L12)）**：
     - ① **Correctness**（正しさ）：ターゲット CPU 上で動く実行バイナリのバイト列までエンドツーエンドで検証
     - ② **Fast compilation**（高速なコンパイル）：Rust の 10 倍速いデバッグビルドと 100ms 未満のインクリメンタルビルドを目標
     - ③ **Fast binaries**（高速なバイナリ）：LLVM O3 に匹敵する、検証済み・セルフホスティングの O3 バックエンドを搭載
2. **`antt/`（証明チェッカー AnTT ―「アント」と発音）**（参照：[`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L7) / [`README.md#L52`](https://github.com/anthropics/rattle/blob/main/README.md#L52)）
   - Rattle の契約・仕様・証明を記述し、機械的に型チェック・検証する専用の **証明支援系（Proof Assistant）** です。
   - Lean の大規模数学ライブラリ Mathlib の大部分（23 万件以上の定理 / Theorems）を変換してチェックできるスケーラビリティを持ちます。
3. **`x86-model/`（x86-64 CPU と Linux の形式モデル）**（参照：[`README.md#L57`](https://github.com/anthropics/rattle/blob/main/README.md#L57) / [`x86-model/x86-examples/README.md`](https://github.com/anthropics/rattle/blob/main/x86-model/x86-examples/README.md)）
   - 「ソースコードは正しかったが、コンパイラ最適化のバグで壊れた機械語が出力された」という抜け穴を塞ぐための部品です。
   - x86-64 命令と Linux プロセスの挙動を数式で定義した **形式モデル（Formal Model）** であり、このモデル上で本物の Linux カーネルを起動して GCC・Python・nginx・Doom まで動かせる精度を備えています。

<details>
<summary>もっと詳しく（読み飛ばして OK）：技術スタックの補足</summary>

- `rattle/` は Rust と同じく所有権（Ownership）・借用（Borrowing）・`struct`・`enum`・ジェネリクス（Generics）・トレイト（Traits）・`async`・SIMD などをサポートしています。
- コンパイラはソースを **中間表現 MIR（Mid-level Intermediate Representation）** に変換し、契約や安全性の条件を **証明義務（Proof Obligation）** として生成して AnTT に渡します。
- AnTT は Agda や Lean に似た構文の **依存型（Dependent Types）** 証明支援系で、基盤理論に **Cartesian Cubical Type Theory（キュービカル型理論）** を採用しています。

</details>

---

## 4. 既存の言語・検証ツールと何が違うのか？

「Rust や既存の形式検証ツール（Verus / Kani / Lean 4 / CompCert）と何が違い、何をトレードオフにしているのか」を整理すると、Rattle の立ち位置が明確になります。

| 言語 / ツール | 主な検証範囲 | 機械語（バックエンド）の検証 | `unsafe` / 生ポインタ・SIMD | 割り切っている点・制約 |
| :--- | :--- | :--- | :--- | :--- |
| **通常の Rust** | 所有権・型による safe 領域のメモリ安全性 | 未検証（`rustc` + LLVM を信頼） | `unsafe` 内は人間の責任（実行時境界チェックあり） | 機能的正しさ（仕様準拠）やパニック不在は保証しない |
| **Kani（Rust 向け）** | 有界モデル検査（指定した上限サイズまでの網羅探索） | 未検証（MIR / CBMC 変換レベル） | ポインタ安全性も上限内で検査可能 | ループ回数やデータ長に上限が必要（任意長の一般証明ではない） |
| **Verus / Creusot** | Rust サブセットの機能的仕様検証（SMT ソルバ Z3 等） | 未検証（標準 `rustc` + LLVM で出力） | 一部対応するが LLVM 最適化やインライン ASM までは追わない | Z3 等の SMT ソルバのブラックボックス挙動と `rustc`/LLVM が TCB に残る |
| **Lean 4 / Coq（Rocq）** | 数学定理・純粋関数プログラムの依存型証明 | 抽出先の C / LLVM コンパイラは通常未検証 | 低レイヤのインライン AVX-512 や Linux `syscall` 直接制御は不得手 | ランタイムや GC を伴うことが多く、ベアメタル級のシステム記述とは距離がある |
| **CompCert（検証済み C）** | C ソースから機械語への意味保存（Coq で証明） | **検証済み** | C の仕様範囲内（高水準な依存型契約言語ではない） | コンパイラの正しさが主眼で、アプリ側の仕様証明支援系は別途必要 |
| **Rattle + AnTT** | `requires`/`ensures` の機能仕様・停止性・メモリ安全性 | **MIR → O3 最適化 → x86-64 ELF バイト列まで検証** | **`unsafe` や AVX-512 インライン ASM も同じ枠組みで証明可能** | **研究プレビュー・監査未実施**。フロントエンド（ソース→MIR）と AnTT カーネルは未検証、x86-64 Linux 専用 |

Rattle の特徴は、**「Rust 風の低レイヤ表現力（Verus に近い開発体験）」「Lean Mathlib 規模を扱える依存型証明支援系（AnTT）」「CompCert のような検証済み最適化バックエンド（`x86-model` 直結）」の 3 つを 1 つのツールチェーンに統合し、AI エージェントが証明項を書きやすい設計に振り切った点**にあります。

---

## 5. 始める前に押さえておく 2 つの制約

1. **研究プレビュー（Research Preview）であり、本番利用は非推奨**
   - 公式 [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L3-L6) で、セキュリティ監査未実施・本番利用不可・外部コントリビューション非受付が明記されています。
   > **研究プレビューです。メンテナンスは行っておらず、外部からのコントリビューションも受け付けていません。Rattle はセキュリティ監査を受けていないため、本番デプロイや、信頼できない・悪意のあるコードの検証には使用しないでください。**
   >
   > 原文（[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L3-L6)）：*"Research preview. Not maintained and not accepting contributions."* / *"Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code."*
2. **公式ターゲットは x86-64 Linux（AVX2 必須）のみで、初回ビルドが非常に重い**（参照：[`rattle/README.md#L29-L65`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L29-L65)）
   - Windows や macOS（特に Apple Silicon）ではそのままネイティブビルドできません。
   - ソースからの初回ブートストラップ（Bootstrapping：コンパイラ自身を段階的に組み上げるビルド）には、目安として 12 コア・32 GiB RAM で 4〜6 時間かかります。
   - そのため本教材では、**環境構築なしで Windows / macOS / Linux のいずれでも Rattle・AnTT の文法・契約設計・証明の仕組みを学べる**構成にしています（実機や VM でのビルド手順は [Step 7](./step07-x86-and-workflow.md)）。

---

## ✅ Step 0 確認ミニクイズ

頭の中で整理してから解答を開いて確認してください（`python3 scripts/check_exercises.py --quiz`、Windows は `python` でも解けます）。

1. **Q1.** Rattle で検証付きビルドが成功したとき、人間はどこまでレビューすれば「意図した仕様通り」と判断してよいでしょうか？
2. **Q2.** リポジトリの `rattle/`・`antt/`・`x86-model/` の役割をそれぞれ挙げてください。
3. **Q3.** 通常のテストと形式検証（Formal Verification）の最も本質的な違いは何ですか？

<details>
<summary>💡 解答例を見る</summary>

1. **A1.** 以下を確認すれば十分です（複雑な実装本体や `proofs/` を 1 行ずつ読む必要はありません）。
   - 関数の契約（`requires` / `ensures` / `#[total]` など）
   - `specs/`（仕様定義）
   - それらがインポートしている定義（`lemmas/` 等）と `BUILD.bazel`（許可された公理やビルド設定）

   ※ ただし、信頼ベース（TCB）が正しいことが前提です（詳細は [Step 7](./step07-x86-and-workflow.md)）。
2. **A2.**
   - `rattle/`：Rust に似た言語本体・コンパイラ・標準ライブラリ・デモ
   - `antt/`：契約・仕様・証明を記述し、機械検証する証明チェッカー（証明支援系）
   - `x86-model/`：x86-64 CPU と Linux プロセスの形式モデル（機械語バイナリまで検証をつなぐ）
3. **A3.** テストは選択した一部の入力（「点」）について実行時の振る舞いを確認します。一方、形式検証は事前条件を満たすすべての入力（「面」）について仕様準拠をコンパイル時に数学的証明で保証します。

</details>

---

### 📚 このステップの公式参照元
- [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md)（研究プレビュー注意書き `#L3-L6`・3 目標 `#L10-L12`・開発動機 `#L14`・3 フォルダ構成 `#L20-L22`・デモ一覧 `#L46-L58`）
- [`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L29-L65)（動作要件・ブートストラップ所要時間）
- [`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L7)（AnTT の概要と発音）

⬅️ [README に戻る](../README.md) ｜ ➡️ 次へ：[Step 1：コード・仕様・証明を 3 フォルダに分ける理由](./step01-project-structure.md)
