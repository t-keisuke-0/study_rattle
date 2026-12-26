# Step 6：証明チェッカー AnTT 入門（依存型とパス型 `≡`）

Rattle の検証エンジンである証明支援系 **AnTT** の基礎文法と、「等しさ（`≡`）」を証明するパス型の仕組みを確認します。普段 Rattle を書くだけなら AnTT の証明を手書きする頻度は多くありませんが、`specs/` の定義やエラーメッセージを読む土台になります。

> 🎯 **このステップのゴール**
> - 証明チェッカー **AnTT** の基本構文と、スペース・Unicode 記号まわりの重要なルールを押さえる
> - **「等価性 `x ≡ y` ＝ 区間 `𝕀`（`0`→`1`）上のパス（関数）」**という直感を掴む
> - `ap f p = λ i. f (p i)` や関数外延性 `λ i x. h x i` がなぜ 1 行で型チェックを通るのか納得する
> - 対話的な証明開発に使う **ホール `?` / プローブ `{! e !}`** と、主要タクティク（`rw` / `simp` / `omega` / `grind` / `auto`）の役割を理解し、[`exercises/step06_antt_paths/`](../exercises/step06_antt_paths/) を解く

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | 依存型（Dependent Types） | 値に依存する型（例：「長さ `n` のリスト」や「`x` と `y` が等しいという命題」）を扱える型システム |
> | パス型（Path Type / `≡`） | キュービカル型理論における等価性。区間 `𝕀` の `0` で `x`、`1` で `y` を返す関数 |
> | 区間（Interval / `𝕀`） | `0` から `1` までの区間。パス関数の引数 `i` が動く範囲 |
> | ホール（Hole / `?`） | 未完成の証明箇所に置くプレースホルダ。AnTT が前提とゴールを教えてくれる |
> | プローブ（Probe / `{! e !}`） | 証明の候補式 `e` が型（ゴール）と合うかを試すための構文 |
> | タクティク（Tactic） | 書き換えや算術・場合分けなどの証明項を自動生成するコマンド |

---

## 1. AnTT（アント）とは？

AnTT は Anthropic が Rattle のために開発した **依存型証明支援系（Dependently-Typed Proof Assistant）** です。公式入門書（[`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L3-L5)）の冒頭で端的に定義されています。

> **AnTT は証明チェッカーです。Agda に似た構文と、Cartesian キュービカル型理論の核を持つ依存型理論です。証明とはあなたが書く項（プログラム）のことです。穴 `?` を置いておくと、AnTT がその穴の前提（コンテキスト）とゴールを教えてくれます。**
>
> 原文（[`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L3-L5)）：*"AnTT is a proof checker: a dependent type theory with Agda-like syntax and a Cartesian cubical core. A proof is a term that you write. You leave a hole, `?`, and AnTT tells you the hole's context and goal."*

通常の静的型付き言語の知識から見ると、AnTT は次の対応関係（**カリー＝ハワード対応 / Curry–Howard Correspondence**）で理解するとスムーズです。

- **命題（Proposition / 主張）** ＝ **型（Type）**（関数のシグネチャに相当）
- **証明（Proof）** ＝ **その型を持つ値・プログラム（Term）**（関数の実装本体に相当）

つまり「ある定理を証明する」ことは、**「その定理を表す型シグネチャに対して、型エラーなく通る関数実装を 1 つ書くこと」**そのものです。

### 一般プログラミング言語からの読み替え（関数型が初めての方へ）

この先に出てくる AnTT 独特の記号は、普段使っている言語に置き換えるとシンプルに読めます。

| AnTT の書き方 | 普段の言語でのイメージ（TS / Rust / Python） | ポイント |
| :--- | :--- | :--- |
| `{A : Type 0}` / `{x : A}` | ジェネリクス `<A>`（型推論で省略可） | 波カッコ `{...}` は呼び出し時に省略できる**暗黙引数** |
| `A → B → C` | `(a: A, b: B) => C` | 引数を 1 つずつ取るカリー化表記（実質「2 引数で `C` を返す関数」） |
| `(x : A) → P x` | 引数の**値 `x`** を戻り値型の中で使う関数 | `x` に応じて戻り値の型（命題）が変わる依存関数型 |
| `λ i. e` / `λ i x. e` | `i => e` / `(i, x) => e`（`lambda i: e`） | 無名関数（ラムダ式）。引数名と本体を `.` で区切る |

### 最初に押さえる 5 つの構文ルール

AnTT は一般的な C/Rust 系言語と字句ルールが異なります。特に**スペースの扱い**はつまずきやすいので先に確認しましょう（参照：[`antt/docs/primer.md#L343`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L343)・[`#L359`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L359)・[`#L901`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L901)）。

| ルール | 正しい書き方 | やりがちなミス |
| :--- | :--- | :--- |
| **1. Unicode 記号を使う** | `→`, `λ`, `×`, `≡`, `↦`, `𝕀` | `->`, `\`, `==` は別扱いまたはエラー |
| **2. 演算子の前後は必ずスペース** | `n + n`, `x ≡ y`, `¬ A` | `n+n` は 1 つの識別子として読まれる |
| **3. リスト `[ ]` の内側もスペース** | `[ 1, 2 ]`, `[ value ]` | `[1]` は単一の識別子とみなされる |
| **4. 関数適用はスペース区切り** | `larger x y`, `cond b t f` | `larger(x, y)` のようにカッコ＋カンマは使わない |
| **5. 定義はデフォルトで中身を展開しない** | 展開させたい定義は `abbrev` または `unfolding f` | 通常の定義は証明時に中身を自動展開しない |

> 💡 **演算子のインポート名について**
> AnTT では `◌`（点線の丸、U+25CC）が引数のプレースホルダです。加算演算子の正式名は `◌+◌`、等号は `◌≡◌` となるため、インポート時は `from Prim.Native.Nat use ℕ, ◌+◌` のように記述します。

---

## 2. AnTT の核心：等価性 `x ≡ y` ＝「区間 `𝕀` 上のパス（道）」

通常の言語では `x == y` は `bool` 値を返しますが、AnTT では等価性 `x ≡ y` を **パス型（Path Type）** として扱います。公式入門書（[`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L53)）の定義を見てみましょう。

> **等しさとはパス型 `x ≡ y` のことで、両端が固定された区間 `𝕀` からの関数です。**
>
> 原文（[`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L53)）：*"Equality is the path type `x ≡ y`, a function out of the interval `𝕀` with fixed ends."*

具体的には、`0` から `1` までの区間 `𝕀` の引数 `i` を受け取り、`i = 0` で `x`、`i = 1` で `y` を返す連続的な関数 `p` を書ければ、`x ≡ y` の証明になります。

![AnTT での等しい（≡）＝スタートからゴールまでの道（パス）](../assets/step06-path-interval.svg)

AnTT の型チェッカーは、与えられた式 `λ i. ...` に **`i = 0` と `i = 1` を代入して両端が主張と一致するか** を機械的にチェックします。

<details>
<summary>もっと詳しく（読み飛ばして OK）：Cartesian Cubical Type Theory</summary>

- この「等価性＝パス関数」という設計は、AnTT の理論基盤である **Cartesian Cubical Type Theory（キュービカル型理論）** に由来します。
- 従来の Martin-Löf 型理論（Lean や Coq/Rocq の標準的な `Eq`）では関数外延性を証明できず公理（Axiom）として追加する必要がありましたが、キュービカル型理論ではパス関数の引数入れ替えだけで計算的に証明できます。

</details>

### パス型が威力を発揮する 3 つの 1 行証明

次の 3 つはいずれも **両端（`i = 0`, `i = 1`）を代入して一致するだけ** で証明が完了します（参照：[`antt/docs/primer.md#L53`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L53)・[`#L945`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L945)）。

#### ① 反射律（Reflexivity / `refl`）：`x ≡ x`

```text
my-refl : {A : Type 0} {x : A} → x ≡ x
my-refl {x = x} = λ i. x
```

- `λ i. x` は区間パラメータ `i` を無視して常に `x` を返す定数パスです。
- `i = 0` でも `i = 1` でも `x` になるため、`x ≡ x` の型チェックを通過します。

#### ② 関数適用（Action on Paths / `ap`）：`x ≡ y → f x ≡ f y`

`x` から `y` へのパス `p` のすべての点に `f` を適用すれば、`f x` から `f y` へのパスがそのまま得られます（Lean の `congrArg`、Agda の `cong` に相当）。

```text
my-ap : {A B : Type 0} (f : A → B) {x y : A} → x ≡ y → f x ≡ f y
my-ap f p = λ i. f (p i)
```

![関数適用 ap：道 p に f をかけて影の道を作る](../assets/step06-path-ap.svg)

- `i = 0` のとき `f (p 0) = f x`
- `i = 1` のとき `f (p 1) = f y`
- たった 1 行 **`λ i. f (p i)`** で証明完了です。

#### ③ 関数外延性（Function Extensionality / `fun_ext`）：`((x : A) → f x ≡ g x) → f ≡ g`

「任意の入力 `x` に対して `f x ≡ g x` なら、関数本体も `f ≡ g`」という定理です。キュービカル型理論では **引数 `x` と `i` の順番を入れ替えるだけ** で証明できます。

```text
my-fun-ext : {A B : Type 0} {f g : A → B} → ((x : A) → f x ≡ g x) → f ≡ g
my-fun-ext h = λ i x. h x i
```

- `i = 0` のとき `λ x. h x 0 = λ x. f x = f`
- `i = 1` のとき `λ x. h x 1 = λ x. g x = g`

> 💡 **エラーメッセージの読み方**
> もし両端（`i = 0` や `i = 1`）が一致しない場合、AnTT は `BoundaryMismatch`（例：`BoundaryMismatch: ... on the face i = 1 ...`）として、どちらの端点がずれているかを明示してくれます（参照：[`antt/docs/primer.md#L230`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L230)）。
>
> 💡 **標準ライブラリのパス操作**：対称律（Symmetry：`x ≡ y → y ≡ x`）は `sym p`、推移律（Transitivity：`x ≡ y → y ≡ z → x ≡ z`）は `p ∙ q` として `std.Path` に用意されています（参照：[`antt/docs/primer.md#L945`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L945)）。

---

## 3. 対話的な証明ワークフロー：ホール `?` とタクティク（Tactic）

### ① ホール `?` とプローブ `{! e !}` による型駆動開発

証明を頭の中だけで一発で書く必要はありません。型チェッカーと対話しながら段階的に埋めます。

- **`?`（ホール / Hole）**：未完成の箇所に `?` を置いて `antt check --allow-holes FILE` を実行すると、現在のコンテキスト（利用可能な前提）とゴール（`⊢ ...` で表される求める型）が表示されます。
- **`{! e !}`（プローブ / Probe）**：候補となる式 `e` を入れてチェックすると、ゴールと型が一致するか・どこが不一致かを報告してくれます。一致すれば `{!` と `!}` を外すだけで完了です。

公式入門書（[`antt/docs/primer.md#L131-L141`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L131-L141)）に掲載されている実際のプローブ出力例を見てみましょう（`{! hu u !}` を試した場面）：

```text
src/Holes.antt:19:49: goal ? in `unit_right₃`
    A : Type ℓ
    ◌⊓◌ : A → A → A
    𝓜 : IsMeet A ◌⊓◌
    u : A
    hu : IsUnit ◌⊓◌ u
    a : A
  ⊢ u ⊓ a ≡ a
  the term in the hole does not fit: expected type `u ⊓ a ≡ ?7 A ◌⊓◌ 𝓜 u hu a`, but this has type `u ⊓ u ≡ u` — here `?7` is the implicit argument {c} of `◌∙◌` (introduced at 19:36)
```

`⊢` より上のインデント行が今使える前提（コンテキスト）、`⊢ u ⊓ a ≡ a` が求めるゴール、最後の行が「候補式 `hu u` の型 `u ⊓ u ≡ u` が期待される型とどうズレているか」を示しています。

### ② 主要タクティク（Tactic）一覧

AnTT には Lean のような `by` ブロック構文はなく、タクティクも通常の式（項）として直接記述します（参照：[`antt/docs/primer.md#L51`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L51)・[`#L818`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L818)・[`#L850`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L850)／`auto` は [`rattle/compiler/proving/derivation/README.md#L76`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L76)）。

| タクティク | 得意分野 | 使用例 |
| :--- | :--- | :--- |
| **`rw`** | 等式（パス）を使ってゴール中の項を書き換える | `rw zero-add refl` |
| **`simp`** | 指定した補題リストで書き換えを反復適用する | `simp zero-add` |
| **`omega`** | 自然数・整数の線形算術（Linear Arithmetic：加算・減算・定数倍・不等号）を自動解決 | `omega` |
| **`cc`** | 合同閉包（Congruence Closure：`a ≡ b, c ≡ d` から `f a c ≡ f b d` 等を導出） | `cc` |
| **`grind` / `grind_qf`** | 算術・等式・`Bool` / `enum` / `Option` の場合分けを統合探索 | `grind_qf`（Rattle の証明で頻出） |
| **`auto`** | Rattle 標準のルールセットを `default_tactic` として登録し、`grind_qf` / `grind` 経由で自動解決 | `pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic` |

### ③ AnTT CLI の主要 5 コマンド（ローカル実行時）

> 実機で `antt` をビルドして試す手順は [Step 7](./step07-x86-and-workflow.md) で紹介します（参照：[`antt/docs/primer.md#L11`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L11)）。

```sh
antt check --allow-holes FILE   # 作業中：? を許しつつゴールとエラーを見る
antt check src                  # 仕上げ：穴もエラーも 0 なら exit 0！
antt info FILE:LINE:COL         # その位置の型・ゴール・定義場所を表示
antt type FILE NAME             # 定義 NAME の型を表示（antt nf で正規形も表示）
antt report FILE                # チェック結果とステップ数を JSON 出力
```

※ `antt nf` は式を最後まで計算しきった形（正規形 / Normal Form）を表示します。

---

## ✏️ Step 6 演習：AnTT で仕様とパス型 `≡` の証明を書く

> ※ 以下の演習は、公式入門書 [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L945) のパス証明に沿って本教材で作成した練習課題です。

ブラウザ版では下のボタンまたは **「✏️ 演習」タブ** から、ローカルでは [`exercises/step06_antt_paths/Paths.antt`](../exercises/step06_antt_paths/Paths.antt) を開いて `?` / `TODO` を埋めてください。

1. `smaller : ℕ → ℕ → ℕ`（2 つの自然数の小さい方を返す `abbrev` 仕様定義）
2. `my-refl`（定数パスによる反射律の証明）
3. `my-ap`（関数 `f` をパス `p` に沿って適用する証明）
4. `my-fun-ext`（関数外延性の 1 行パス証明）
5. `pair-path`（2 つのパス `p : a ≡ a'` と `q : b ≡ b'` からタプル（ペア）のパス `Path (A × B) (a, b) (a', b')` を作る。※ AnTT ではタプルの型が自動推論されないため、明示的に `Path (A × B)` と書きます）

> 💡 **ヒント**：迷ったら「`i = 0` と `i = 1` を代入したとき、両端が求める型と一致するか？」を確認してください。

<details>
<summary>ローカル CLI でセルフチェックする場合のコマンド</summary>

```sh
# macOS / Linux（Windows は python3 → python）
python3 scripts/check_exercises.py --step 6
```

</details>

---

### 📚 このステップの公式参照元
- [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md)（概要 `#L3-L5`・5 コマンド `#L11`・設計と他系比較 `#L51-L53`・`BoundaryMismatch` `#L230`・構文とスペース規約 `#L343-L359`・タクティク `#L818-L850`・`abbrev`/`unfolding` `#L901`・パス型 `#L945`）
- [`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L7)（Cartesian cubical type theory 基盤の説明）
- [`rattle/compiler/proving/derivation/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L76)（`auto` と `default_tactic` の動作）

⬅️ 前へ：[Step 5：ループの証明（ループ不変条件と停止性の尺度）](./step05-loops-and-invariants.md) ｜ ➡️ 次へ：[Step 7：MIR → `x86-model` の検証・実機ビルド・AI 連携](./step07-x86-and-workflow.md)
