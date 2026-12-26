# Step 1：コード・仕様・証明を 3 フォルダに分ける理由

> 🎯 **このステップのゴール**
> - Rattle のビルド単位（パッケージ相当）である **クレート（Crate）** の基本ディレクトリ構成を覚える
> - 実装（`src/`）・仕様（`specs/`）・証明（`proofs/`）を分離する設計意図を理解する
> - 通常モード（Plain Rattle）と Rust 互換モード（`#![dialect(Rust)]`）の使い分けを知る

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | クレート（Crate） | Rust / Rattle におけるライブラリまたはバイナリのビルド単位（他言語のパッケージ／モジュール相当） |
> | 仕様（Specification / `specs/`） | 契約の中で参照する「期待される振る舞い（What）」の数学的定義 |
> | 補題（Lemma / `lemmas/`） | 他のクレートからも再利用できる証明済みの補助定理 |
> | タクティク（Tactic） | 証明義務を自動で探索・構築してくれる自動化コマンド（`auto`・`grind_qf` 等） |
> | 方言（Dialect） | 同じ言語内で契約の厳格さや安全性チェック方式を切り替えるモード |

---

## 1. Rattle クレートの基本フォルダ構成

公式ガイド（[`rattle/docs/GUIDE.md#L7`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L7)）・リファレンス（[`rattle/docs/REFERENCE.md#L9`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L9)）では、1 つのクレートを次のレイアウトで構成します。

```text
my_crate/
├── BUILD.bazel      # Bazel のビルド定義（rattle_library / rattle_binary）
├── src/
│   └── lib.rt       # ① 実装コード ＋ 契約（ライブラリは lib.rt、アプリは main.rt）
├── specs/
│   └── Lib.antt     # ② 仕様（契約の中で使う数学的な言葉の定義）
├── proofs/
│   ├── Lib.antt     # ③ 証明（自動タクティク指定や手動の証明）
│   └── Invariants.antt # ループ不変条件や停止性の尺度（必要なときだけ）
└── lemmas/          # （任意）他のクレートからも再利用したい補題（証明済みの定理）
```

- **`BUILD.bazel`**：ビルドシステム Bazel 用のターゲット定義（ライブラリ名・依存クレート・許可する公理など）。
- **`src/`**：実装コードと関数の契約（`requires` / `ensures` 等）。
- **`specs/`**：契約から参照する数学的な仕様定義（AnTT で記述）。
- **`proofs/`**：証明コード。単純な証明は自動タクティク指定だけで済むことが多く、ループを含む場合は `Invariants.antt` にループ不変条件（Loop Invariant）や停止性の尺度（Termination Measure）を置きます。
- **`lemmas/`**：他クレートへ公開・再利用したい証明済み補題（Lemma）を置く任意フォルダ。

> 💡 **拡張子の使い分け**
> - **`.rt`**：Rattle ソースファイル（契約を記述可能）。
> - **`.rs`**：契約なしの Rust ソースファイル（後述の Rust 方言として扱われます）。
> - **`.antt`**：証明チェッカー AnTT（Proof Assistant）用の仕様・証明ファイル。

---

## 2. なぜ 3 つのフォルダに分けるのか？

「全部 1 ファイルにまとめた方が手軽では？」と思うかもしれませんが、公式ガイド（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L9)）に明快な理由が書かれています。

> **クレートはコード・仕様・証明を別々のフォルダに分けて置きます。そのクレートが何を約束しているかを知るには、契約、`specs/`、それらが読み込む定義、そして Bazel ファイルだけを読めば十分です。証明は AnTT がチェックしてくれるからです。**
>
> 原文（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L9)）：*"A crate keeps its code, specifications and proofs in separate folders. To learn what a crate promises, you only need to read its contracts, its `specs/`, the definitions that they import, and its Bazel file, since AnTT checks the proofs for you."*

つまり、**「人間がレビューすべきインターフェース・仕様（What）」と「AnTT の機械検証に任せられる実装・証明（How）」を、ファイル単位で明確に分離する**ためです。

![人間がレビューする範囲と機械が検証する範囲](../assets/step01-three-folders.svg)

- **人間がレビューする範囲**：契約（`requires` / `ensures` / `#[total]`）・`specs/`・契約がインポートする `lemmas/` 等・`BUILD.bazel`
  - 短く意図が明確に保たれるため、レビュー負荷を抑えられます。
- **機械検証に任せる範囲**：関数本体（`src/` の中身）と `proofs/`
  - 最適化で複雑になっても、AnTT が契約との整合性を検証するため、原則として人間が `proofs/` を 1 行ずつ精査する必要はありません。

> 💡 補足：「機械検証に任せられる」のは、Rattle や AnTT などの **信頼ベース（Trusted Computing Base / TCB）** が正しいことが前提です（限界と既知の課題は [Step 7](./step07-x86-and-workflow.md) で解説します）。

---

## 3. 最小クレートの全体像を見てみよう

公式テスト（[`rattle/tests/programs/separate/a/`](https://github.com/anthropics/rattle/tree/main/rattle/tests/programs/separate/a)／手元では `vendor/rattle/rattle/tests/programs/separate/a/`）をもとにした最小例を [`examples/step02_max/`](../examples/step02_max/) に用意しています。ここでは全体のつながりだけ掴めば十分です（文法の詳細は Step 2 で解説します）。

### ① `BUILD.bazel`（ビルド定義）

```python
load("@rattle//bazel:rules.bzl", "rattle_library")

rattle_library(
    name = "my_max",
)
```

> 実行バイナリには `rattle_binary` を使い、標準ライブラリ等を利用する場合は `deps = ["@rattle//library/std"]` を追加します。
> ビルドを実行すると、**コンパイルと同時にすべての証明チェックが走り、未証明の項目が 1 つでもあればビルドエラーで停止**します。

### ② `src/lib.rt`（実装 ＋ 契約）

```rust
#[total]
pub fn max(x: u8, y: u8) -> u8
    ensures { result ≡ specs.larger x y }
{
    if x < y { y } else { x }
}
```

`ensures` で「戻り値 `result` が `specs.larger x y` と等しい（`≡`）」ことを宣言しています。

### ③ `specs/Lib.antt`（仕様定義）

```text
from Prim.Native.Nat use ℕ
from native.Bool use ltb
from std.Bool use cond

abbrev pub larger : ℕ → ℕ → ℕ
larger x y = cond (ltb x y) y x
```

`x < y` なら `y`、そうでなければ `x` を返す数学的定義 `larger` です。

### ④ `proofs/Lib.antt`（証明）

もっとも手軽なのは、既定タクティク（`default_tactic`）として自動証明 `auto` を登録するパターンです（参照：[`rattle/docs/GUIDE.md#L168`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L168)）。

```text
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
```

手動で証明を書く場合は、コンパイラが自動生成した証明義務（Proof Goal：`needs.max-needs`）のレコードの各フィールドを埋めていきます（参照：[`rattle/docs/GUIDE.md#L145`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L145)／公式例を `my_max` クレート向けに調整）。

```text
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

use Rattle.my_max.crate.needs as needs
from std.Logic use inl, inr

pub max {𝓁} : needs.max-needs {𝓁}
max = record { returns = λ known. elim known.if-x-y.branch [ inl way ↦ grind_qf | inr way ↦ grind_qf ] }
```

**ポイント：** 現時点で `proofs/Lib.antt` の細かい構文を暗記する必要はありません。
**「Rattle の証明とは、コンパイラが生成した証明義務レコードのフィールドを（自動タクティクまたは手動で）埋めていく作業」**という全体像だけ押さえておきましょう。

---

## 4. 2 つのモード（方言 / Dialect）：Plain Rattle と `#![dialect(Rust)]`

公式ガイド（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L37)）では、既存 Rust コードから段階的に移行できるよう、**2 つの方言（Dialect）** を混在させる運用が紹介されています。

> **いちばん手軽に始める方法は、`#![dialect(Rust)]` または `.rs` ファイルで使える Rust 方言です。**
>
> 原文（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L37)）：*"The easiest way to get started is the Rust dialect, which you get from `#![dialect(Rust)]` or a `.rs` file."*

| モード | 有効化の方法 | オーバーフロー・配列範囲外アクセス | 保証される範囲 |
| :--- | :--- | :--- | :--- |
| **Rust 方言（Rust Dialect）** | ファイル先頭に `#![dialect(Rust)]`、または拡張子 `.rs` | 実行時チェックが入り、違反時はパニック（通常の Rust と同じ） | **メモリ安全性（未定義動作 / Undefined Behavior がないこと）**を契約なしで自動証明（パニック・無限ループ・論理バグは起きうる） |
| **Plain Rattle（通常モード）** | 通常の `.rt` ファイル | 実行時チェックなし → 代わりに **コンパイル時に安全性の証明が必須** | メモリ安全性に加えて、**パニックしない・必ず終わる・仕様どおりの結果を返す**ことまで証明可能 |

公式サンプル [`rattle/tests/first_programs/bank/src/main.rt`](https://github.com/anthropics/rattle/blob/main/rattle/tests/first_programs/bank/src/main.rt) は `#![dialect(Rust)]` を使って通常の Rust とほぼ同じ形で書かれています。
まず Rust 方言で実装を動かし、重要なモジュールから段階的に Plain Rattle へ切り替えて契約を足していく戦略も取れます。

---

## ✏️ Step 1 設計ワーク（手を動かして確認）

次の 5 つの要素を、どのファイル（`BUILD.bazel` / `src/lib.rt` / `specs/Lib.antt` / `proofs/Lib.antt` / `proofs/Invariants.antt`）に配置すべきか分類してみましょう。

1. 「リスト内の合計を計算する数学的な定義 `sum_list`」
2. 「実行ファイル名 `calc` と依存ライブラリ `std` の宣言」
3. 「`for` ループの途中で成り立つ性質（ループ不変条件）」
4. 「`pub fn add_safe(a: u8, b: u8) -> u8` の本体と `requires` / `ensures`」
5. 「証明ゴールを自動タクティク `auto` で解く設定」

<details>
<summary>💡 解答を見る</summary>

1. `specs/Lib.antt`（契約から `specs.sum_list` として参照する数学的仕様定義）
2. `BUILD.bazel`（`rattle_binary` / `rattle_library` と `deps` を書くビルド定義）
3. `proofs/Invariants.antt`（ループ不変条件や停止性の尺度を配置する専用ファイル）
4. `src/lib.rt`（実装と契約はセットで `.rt` に記述する）
5. `proofs/Lib.antt`（`default_tactic` の指定や各関数の手動証明を記述する）

</details>

---

### 📚 このステップの公式参照元
- [`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)（クレート構成 `#L7`・3 フォルダ分離の理由 `#L9`・Rust 方言 `#L35-L37`・証明と `default_tactic` `#L145-L168`）
- [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L9)（クレート構成・`BUILD.bazel` の詳細）
- [`rattle/tests/programs/separate/a/`](https://github.com/anthropics/rattle/tree/main/rattle/tests/programs/separate/a)（`max` 最小クレートの原典）
- [`rattle/tests/first_programs/bank/src/main.rt`](https://github.com/anthropics/rattle/blob/main/rattle/tests/first_programs/bank/src/main.rt)（`#![dialect(Rust)]` の公式サンプル）

⬅️ 前へ：[Step 0：Rattle とは？ テストと形式検証の違い](./step00-overview.md) ｜ ➡️ 次へ：[Step 2：契約プログラミングの基本（`#[total]`・`requires`・`ensures`）](./step02-contracts.md)
