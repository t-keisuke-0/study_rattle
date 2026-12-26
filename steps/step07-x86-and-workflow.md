# Step 7：MIR → `x86-model` の検証・実機ビルド・AI 連携

> 🎯 **このステップのゴール**
> - ソースコードだけでなく **MIR → 機械語（x86-64 ELF バイナリ）まで意味保存を検証するパイプライン** を理解する
> - **信頼ベース（Trusted Computing Base / TCB）** の範囲と、Rattle が保証しない項目を正確に把握する
> - Linux / Windows（WSL2）/ macOS それぞれの環境で、`antt` 単体および Rattle 本体を試す現実的なルートを知る
> - 公式 `skills/` を活用し、AI エージェントと協働して公式コードベースを読み解く方法を身につける

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | 中間表現 MIR（Mid-level Intermediate Representation） | Rattle コンパイラ内部の中間表現。形式的な意味論と契約の証明義務はこの層で定義される |
> | `x86-model`（x86 Formal Model） | x86-64 命令と Linux プロセスの振る舞いを数式で定義した形式モデル |
> | 信頼ベース（Trusted Computing Base / TCB） | 検証の前提として「正しいと仮定する」必要があるコンポーネント群 |
> | セルフホスティング（Self-hosting） | コンパイラ自身をその言語（Rattle）で実装すること |
> | ブートストラップ（Bootstrapping） | 既存の小さな処理系から段階的にセルフホスティングコンパイラを構築する手順 |

---

## 1. ソースコードから x86-64 バイナリまでのエンドツーエンド検証

従来の多くの形式検証ツールは、ソースコードや中間表現が仕様を満たすところまでを検証対象とします。しかし、その後のコンパイラ最適化（Optimization）やコード生成（バックエンド / Backend）にバグがあれば、せっかく証明した性質も最終的な実行ファイルでは壊れてしまいます。

Rattle はこのギャップを埋めるため、**MIR → 最適化（O3 含む）→ x86-64 機械語**の変換自体にも意味保存（Semantics Preservation）の証明を与えています。公式 [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L38) の説明を見てみましょう。

> **Rattle はコンパイラの中間表現である MIR 上に形式的な意味論を完全に定義しており、関数の契約は MIR 上の証明義務へと変換されます。その後、コンパイラは検証済みのバックエンドを通して MIR を x86 Linux 実行ファイルへ変換し、各バックエンドは元のプログラムの意味が保たれることを証明します。現時点では表面言語（ソースコード）の意味論は定義されていないため、Rattle ソースから MIR へのフロントエンドの変換は信頼する前提となっています。**
>
> 原文（[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L38)）：*"Rattle has fully defined formal semantics on its MIR, the compiler's intermediate representation, and a function's contracts are lifted into proof obligations over its MIR. The compiler then lowers MIR into an x86 Linux executable via its verified backends, and each backend has to prove that it preserves the original program's semantics. Because the surface language does not currently have defined semantics, the frontend's compilation of Rattle source to MIR is trusted."*

![Rattle コードから MIR・x86-model を経て実行ファイルになる流れ](../assets/step07-mir-to-x86.svg)

### 信頼ベース（Trusted Computing Base / TCB）と保証対象外

どのような検証システムにも、「ここは正しいと仮定する」土台である **信頼ベース（Trusted Computing Base / TCB）** が必ず残ります。
Rattle の公式文書 [`rattle/docs/THREAT_MODEL.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md) と [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L68-L78) は、この信頼ベースと既知の穴を率直に列挙しています。

> **信頼ベースが正しいという前提のもと、Rattle は「証明を書いた人が不注意だったり近道を探していたりしても、証明を読まずにプログラムを信頼できる」ように設計されています。**
>
> 原文（[`rattle/docs/THREAT_MODEL.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#L3)）：*"Given a correct trusted base, Rattle is designed so that you can trust a program without reading its proofs, even if their author is careless or looking for a shortcut."*

概要として、次の領域は**信頼する前提**または**保証対象外**です。

- **フロントエンドと AnTT カーネル**：ソース→MIR 変換や高速版 AnTT カーネル自体は TCB に含まれる
- **`x86-model` と実機の一致**：大規模テストで検証されているが、物理 CPU や Linux カーネル自体にバグがないことは仮定
- **リソース枯渇によるアボート（特にスタックオーバーフローの空虚な契約成立）**：スタックオーバーフローや通常のヒープ枯渇はデフォルト契約では除外されません
- **誤解を招く契約パターン（Contracts that mislead）**：パターン内の定数名が警告なしで新規変数束縛になり、意図より弱い契約になるケースがある
- **FFI（Foreign Function Interface）**：外部 C 関数の契約は公理（Axiom）として無検証で仮定される
- **無検証ビルド（`--unproved` / `proved = False`）**：安全コードを含め一切の保証なし
- **実行時間・メモリ・サイドチャネル**：実行時間・メモリ使用量・定数時間性（Constant Time / タイミング攻撃耐性）は対象外

> [!WARNING]
> **実務レビューで絶対に押さえるべき 2 大トラップ（公式 `THREAT_MODEL` より）**
> 1. **即座にスタックオーバーフローするプログラムは「あらゆる契約」を満たしてしまう**（[`THREAT_MODEL.md#L13`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#L13)）
>    バックエンドの定理はあらゆる関数呼び出しでのスタックオーバーフローを許容しています。そのため、起動直後にスタックを使い潰して落ちるプログラムは、たとえ `#[total]` やどんな `ensures` が付いていても**空虚に（vacuously）契約を満たしたことになってしまいます**。証明が通っても、実際に実行して処理が進行する（make progress）ことの確認は必須です。
> 2. **契約パターン内の定数名・リテラルは「新規変数の束縛」になり、何でも通ってしまう**（[`THREAT_MODEL_DETAILS.md#L110-L120`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL_DETAILS.md#L110-L120)）
>    契約や `specs/` のパターンマッチで `elim result [ Some LIMIT ↦ ... | None ↦ ... ]` や `Some 1u8`、スペースなしの `x∷[]` と書くと、コンパイラは**警告を一切出さずに `LIMIT` や `x∷[]` を新しい変数名として束縛し、どんな `Some` やリストにもマッチさせてしまいます**。定数と比較するときはパターンではなく `result ≡ Some types.LIMIT` と等式で書く必要があります。

<details>
<summary>もっと詳しく（読み飛ばして OK）：公式 THREAT_MODEL.md の 7 項目</summary>

※ 以下は [`rattle/docs/THREAT_MODEL.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#L19-L60) および [`antt/README.md#L67`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L67) に基づく要約です。

1. **ソース → MIR 変換（フロントエンド / Frontend）**：表面言語の意味論が未定義のため TCB に含まれます（ただし AnTT 呼び出し部を除き、フロントエンド自身のメモリ安全性は証明済み）。また最終的な `rattle` 実行ファイル自体は AnTT と musl を静的リンクし、無検証でビルドされます。フロントエンドにはメソッド解決などの既知のミスコンパイルも残っており、証明は「ソースの見た目」ではなく「生成された MIR」に対して行われます。
2. **AnTT 本体（Rust 実装）**：実用版の高速カーネル（Kernel）・エラボレータ・キャッシュは未検証の Rust コードであり、カーネルを 1 行ずつ通読した人間はまだいません（なお `antt-core` の低速版カーネル規則には Aeneas による検証用モデルが存在します）。
3. **`x86-model` と実ハードウェアの一致**：Linux 起動や GCC・Doom 実行レベルでテストされていますが、実 CPU / Linux カーネルにバグがなく、デバッガ（Debugger）や `/proc` 経由のメモリ改ざんがないこと等が実行環境前提となります。
4. **リソース枯渇によるアボート（Abort）**：スタックオーバーフロー（`SIGTRAP`）、通常のヒープ枯渇、スレッド枯渇、過度に深いジェネリクスや巨大型による停止はデフォルト契約では防げません（ヒープ枯渇は `specs/Allows.antt` 等の制限記述と `try_` 系 API で防止可能）。
5. **FFI（外部関数呼び出し）**：宣言された契約が公理として扱われ、1 つでも誤った公理があればメモリ安全性を含む全保証が崩れます（最終バイナリの定理も FFI 呼び出しをカバーしません）。
6. **`proved = False` / `rattle build --unproved`**：証明をスキップしたビルドには安全コードを含め何の保証もありません。また未リンクのライブラリ単体では一部の検証が走りません。
7. **時間・メモリ・サイドチャネル（Side Channel）・既知の穴**：実行時間や定数時間性（Constant Time）は保証対象外です。また `Cell` / `Mutex` / アトミック変数の中身は契約から見えず任意の 2 つが等しいとみなされる点（`ensures { result ≡ a }` が別の `Cell` `b` を返しても成立する点）なども [`THREAT_MODEL_DETAILS.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL_DETAILS.md#L145-L150) に列挙されています。

</details>

---

## 2. セルフホスティングとブートストラップ（Bootstrapping）

Rattle コンパイラは **Rattle 自身で書かれたセルフホスティング（Self-hosting）コンパイラ**であり、プリビルドバイナリは配布されていません。公式 [`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L15) はビルドの仕組みを次のように説明しています。

> **Rattle コンパイラは Rattle 自身で書かれているため、最初は別の何かでコンパイルする必要があります。そのために AnTT を使っており、ビルド済みの Rattle バイナリなしにソースからツール群全体を構築できます。**
>
> 原文（[`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L15)）：*"The Rattle compiler is written in Rattle, so something else has to compile it first. We use AnTT for this, which means that you can build the whole toolchain from source without a prebuilt Rattle binary."*

![コンパイラを自分自身で育てるブートストラップの 3 段階](../assets/step07-bootstrap.svg)

Stage 3 で自分自身を繰り返しビルドし、最後の 2 つの O3 ビルドがバイト単位で完全一致することを確認することで、何度作り直しても結果がぶれないことをチェックしています。

---

## 3. 実機で動かしてみたい場合の 2 つのルート（OS 別ガイド）

> [!NOTE]
> 本教材の学習・演習・クイズを進めるだけなら、ビルドは不要です。実際にツールチェーンを手元で触りたい場合のガイドとして参照してください。
> ※ 公式の動作要件（x86-64 Linux + AVX2）は [`rattle/README.md#L29-L65`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L29-L65)・[`antt/README.md#L57`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L57) に基づいています。Windows（WSL2 / NTFS）および macOS 向けの補足は本教材独自のガイドです。

| 環境 | 本教材の演習・コード読解 | `antt` 単体ビルド | Rattle 本体フルビルド |
| :--- | :---: | :---: | :---: |
| **x86-64 Linux（AVX2）** | ◎ そのまま OK | ◎ 公式テスト済み | ◎ 公式サポート（32 GiB RAM 推奨） |
| **Windows（x86-64 PC）** | ◎ そのまま OK（`vendor/` の clone は `sparse-checkout` 推奨） | ◎ WSL2（Ubuntu）内で可能 | ○ WSL2 内で可能（32 GiB RAM・AVX2 必須） |
| **macOS（Apple Silicon / M1〜M4）** | ◎ そのまま OK（通常の `git clone` 可） | △ Cargo ビルドは試せるが公式未テスト（確実なのは Linux VM） | ✕ ネイティブ不可（AVX2 必須のため **x86-64 Linux クラウド VM** を推奨） |
| **macOS（Intel Mac）** | ◎ そのまま OK（通常の `git clone` 可） | ○ Lima / Docker 等の x86-64 Linux VM 内で可能 | ○ 32 GiB RAM 以上なら x86-64 Linux VM で可能（クラウド VM も手軽） |

> ⚠️ **Windows（NTFS）での clone 時の注意点**
> 上流リポジトリには NTFS でチェックアウトできない 4 ファイル（予約名 `con.rs` / `Con.antt` および `*` を含む `pushout_iso*.antt`）が含まれるため、Windows 上で閲覧用に clone する場合は [README の `sparse-checkout` 手順](../README.md) を使ってください（シンボリックリンクが 1 行テキストになった場合はリンク先を直接開くか、開発者モード＋`-c core.symlinks=true` を利用）。
> **実際にビルド・実行する場合は、必ず WSL2 の Linux ファイルシステム（`~/` 配下）または x86-64 Linux VM 内で clone してください。**

<details>
<summary>もっと詳しく（読み飛ばして OK）：WSL2 のメモリ上限と macOS APFS</summary>

- WSL2 のデフォルトメモリ上限はホスト RAM の 50% のため、32 GiB RAM の Windows PC でフルビルドする場合は `%USERPROFILE%\.wslconfig` でメモリ上限を引き上げる必要があります。
- macOS（APFS）では予約名や `*` の制限がなく、大文字・小文字の衝突ファイルも 0 件のため、閲覧用の `git clone` はそのまま成功します。

</details>

### ルート A（推奨・手軽）：証明チェッカー `antt` 単体をビルドして試す

Rattle 本体のブートストラップ（4〜6 時間・32 GiB RAM）を行わなくても、**`antt` 単体であれば Cargo で約 15 分・9 GiB RAM 程度でビルドできます**（公式 [`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#getting-started) より。x86-64 Linux でテスト済み）。

```bash
# x86-64 Linux（または Windows WSL2 / Intel Mac の Linux VM 等）上で実行
# 必要ツール: rustup（rust-toolchain.toml の nightly を自動取得）＋ C コンパイラ（mimalloc 用）
git clone --depth 1 https://github.com/anthropics/rattle.git ~/rattle
cd ~/rattle/antt
cargo build --release -p antt -p antt-core

# 1. 完成済みサンプルの検証（exit 0 で正常完了！）
./target/release/antt check docs/primer/src/Toy.antt

# 2. 意図的に穴（?）とプローブ（{! ... !}）が残された教材でゴール表示を体験
./target/release/antt check --allow-holes docs/primer/src/Holes.antt
```

これだけで、Step 6 で学んだホール `?` のゴール表示、`antt info`、`omega` / `grind` タクティクを実機で体験できます。

> 💡 `docs/primer/src` ディレクトリ全体には意図的に未完成の `Holes.antt` が含まれるため、`antt check docs/primer/src` は仕様通り exit 1 で終了します。

### ルート B（本格派）：Rattle コンパイラ本体をブートストラップして `.rt` を検証・実行する

**公式の動作要件**（参照：[`rattle/README.md#L29-L65`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L29-L65) / `x86-examples` のカーネル要件は [`x86-model/x86-examples/README.md#L34`](https://github.com/anthropics/rattle/blob/main/x86-model/x86-examples/README.md#L34)）：
- **OS / CPU**：**x86-64 Linux（AVX2 必須）**（Apple Silicon Mac や低スペック PC では EC2 / GCE 等の x86-64 Linux VM を一時利用するのが現実的。`x86-model` の `x86-run` は Linux カーネル 6.7 以上が必要）
- **RAM**：ブートストラップに **32 GiB**（通常利用は 16 GiB〜）
- **ディスク**：10 GB 以上（全テスト実行時は 100 GB 推奨）
- **ツール**：`rustup`（Cargo）、`gcc`、Bash 4.4+、GNU coreutils 8.31+、Bazelisk（`bazel` として配置）
- **所要時間**：12 コア環境で **4〜6 時間**

```bash
cd ~/rattle/rattle
(cd ../antt && rustup target add x86_64-unknown-linux-musl)
./bootstrap.sh
# ※ 途中 1 時間ほど無出力になることがありますが正常です。完了すると build/rattle ができます。

# サンプルプログラムの証明＆実行！
echo hello | bazel run //tests/programs/cat
bazel test //tests/runner/stack:stack_test

# 開発中の高速な差分チェック（証明を部分再チェック）
bazel run //PACKAGE:NAME.dev -- --only PREFIX
```

---

## 4. 公式 `skills/` と AI エージェントで公式コードベースを読み解く

公式リポジトリ（手元では `vendor/rattle/`）には、AI エージェントが Rattle / AnTT の文法と落とし穴を正確に扱うためのスキル定義（Agent Skills 形式）が同梱されています。

- [`skills/rattle/SKILL.md`](https://github.com/anthropics/rattle/blob/main/skills/rattle/SKILL.md)
- [`skills/antt/SKILL.md`](https://github.com/anthropics/rattle/blob/main/skills/antt/SKILL.md)
- [`AGENTS.md`](https://github.com/anthropics/rattle/blob/main/AGENTS.md)

[README の手順](../README.md) で `vendor/rattle/` に公式リポジトリを clone しておけば、32 GiB の Linux マシンがなくても AI エージェントに次のようなプロンプトを投げて公式デモを深く解析できます。

### そのまま使える学習プロンプト例

1. **最小クレートの契約・仕様・証明のつながりを解析する**
   > `vendor/rattle/rattle/docs/GUIDE.md` と `vendor/rattle/rattle/tests/programs/separate/a/` だけを読んで、`max` の契約・仕様・証明がどう繋がっているか図解して。ビルドは不要。
2. **検証済み `zlib` の 500 行仕様を読む**
   > `vendor/rattle/rattle/examples/zlib/README.md` と `format/specs/`・`common/specs/` 等を読んで、500 行の仕様で何を保証しているのか整理して。
3. **検証済み式コンパイラ `exprc` の「1 行の定理」を読む**
   > `vendor/rattle/rattle/examples/exprc/README.md` を読んで、「x86 バイナリの出力＝インタプリタの結果」という定理がどう表現されているか解説して。

---

## 🎓 Step 7 総合演習：契約レビューで「仕様の抜け穴」を見抜く

> ※ 以下の 4 問は、公式の契約ルールと既知の落とし穴（[`GUIDE.md#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)・[`Prelude.antt#L7`](https://github.com/anthropics/rattle/blob/main/rattle/logic/generated/src/Prelude.antt#L7)・[`THREAT_MODEL_DETAILS.md#L114`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL_DETAILS.md#L114)）を踏まえて作成したレビュー演習です。

Rattle による開発では、**人間が契約と仕様の抜け穴（仕様バグ）を見抜く力**が最も重要です。AnTT は「書かれた契約が実装と一致しているか」は厳密に検証しますが、**「その契約が意図した要件を十分に言い尽くしているか」までは判断できない**ためです。

次の 4 つの契約には、それぞれ「抜け穴」または「証明が通らない不備」があります。指摘・修正してみてください。

### 問題 1：ズルが通るソート関数の契約？
```rust
#[total]
pub fn sort(xs: &mut [u8])
    ensures { specs.IsSorted xs.new }
```
> もし AI が `xs` の要素をすべて `0` で上書きする実装を書いた場合、この契約は通ってしまうでしょうか？ どう修正すべきでしょうか？

### 問題 2：除算で欠けている事前条件は？
```rust
#[total]
pub fn safe_div(a: u8, b: u8) -> u8
    ensures { result ≡ a / b }
{
    a / b
}
```
> Plain Rattle でこの関数をビルドすると、なぜコンパイルエラーになるでしょうか？

### 問題 3：残高の合計が保存される送金関数
`transfer(from: &mut u64, to: &mut u64, amount: u64)` を設計するとき、必要な `requires`（2 つ）と `ensures`（残高更新と合計保存）を書いてみてください。

### 問題 4：定数と一致することを保証したつもりのパターン契約？
```rust
pub const LIMIT: u8 = 100;

#[total]
pub fn cap_at_limit() -> Option<u8>
    ensures { elim result [ Some LIMIT ↦ ⊤ | None ↦ ⊥ ] }
{
    Some(42) // ← 100 ではなく 42 を返している！
}
```
> 作成者は「必ず `Some(100)` を返す」と約束したつもりですが、実は `Some(42)` を返すバグ実装でも**警告なしで証明が通ってしまいます**。なぜでしょうか？ どう書き直すべきでしょうか？

<details>
<summary>💡 総合演習の解答・解説を見る</summary>

1. **問題 1 の答え**：
   はい、全要素を `0` で埋めても `IsSorted`（昇順）は真になるため、**証明が通ってしまいます**。
   `ensures { (specs.IsSorted xs.new) × (specs.IsPermutation xs.old xs.new) }`（または `std.List.Perm`）のように、「**元の配列の順列（Permutation：要素の並べ替え）であること**」を論理積 `×` で併記する必要があります。
2. **問題 2 の答え**：
   `b == 0` のときにゼロ除算（Division by Zero）が起こるため、Plain Rattle の `/` 演算子が要求する証明義務（`nonzero_div`：`b ≠ 0`）を満たせずコンパイルエラーになります。
   `requires { 0 < b }`（または `b ≢ 0`）を追加する必要があります。
3. **問題 3 の答え**：
   - **`requires`（2 つ）**：
     1. `amount ≤ from.old`（送金元のアンダーフロー / Underflow 防止）
     2. `to.old + amount < 2 ^ 64`（送金先の `u64` オーバーフロー / Overflow 防止。Rattle のプレリュード / Prelude では累乗 `2 ^ 64` が利用可能）
   - **`ensures`**：
     - `(from.new ≡ from.old - amount) × (to.new ≡ to.old + amount)`
     - （この 2 式から合計の保存 `from.new + to.new ≡ from.old + to.old` も自動的に導かれます）
4. **問題 4 の答え**：
   AnTT のパターン内でコンストラクタではない名前 `LIMIT` を書くと、定数参照ではなく **「新しい変数 `LIMIT` の束縛（ワイルドカード相当）」として解釈され、任意の `Some(_)` にマッチしてしまう**ためです（参照：[`THREAT_MODEL_DETAILS.md#L114`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL_DETAILS.md#L114)）。
   定数と等しいことを契約にする場合は、パターンではなく **`ensures { result ≡ Some types.LIMIT }`** と等式で記述します。

</details>

---

## 総仕上げ：演習と理解度クイズ

ブラウザ版ではナビの **「✏️ 演習」** と **「❓ クイズ」** から全項目の総復習ができます。ローカル CLI で実行する場合は以下のコマンドが使えます。

```sh
# macOS / Linux（Windows PowerShell は python3 → python）
python3 scripts/check_exercises.py
python3 scripts/check_exercises.py --quiz
```

さらに深く学びたい場合は、公式ドキュメント（手元に clone 済みなら `vendor/rattle/` 配下）へ進みましょう。
- [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md)（MIR → x86 パイプライン `#L38`・セキュリティ注意事項 `#L68-L78`）
- [`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md)（ブートストラップ `#L13-L23`・ビルド要件 `#L29-L65`）
- [`rattle/docs/THREAT_MODEL.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)（信頼ベース・保証対象外・既知の穴）
- [`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)（Rattle 公式ガイド）
- [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md)（Rattle 公式リファレンス）
- [`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L57-L67)（`antt` 単体ビルド・信頼ベース）
- [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md)（AnTT 公式入門書）
- [`x86-model/x86-examples/README.md`](https://github.com/anthropics/rattle/blob/main/x86-model/x86-examples/README.md#L34)（Linux カーネル 6.7+ 要件）

⬅️ 前へ：[Step 6：証明チェッカー AnTT 入門（依存型とパス型 `≡`）](./step06-antt-basics.md) ｜ 🏠 [README に戻る](../README.md)
