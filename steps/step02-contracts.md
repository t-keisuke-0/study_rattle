# Step 2：契約プログラミングの基本（`#[total]`・`requires`・`ensures`）

> 🎯 **このステップのゴール**
> - 事前条件（`requires`）と事後条件（`ensures`）の責任分担を理解する
> - 関数属性 `#[total]`・`#[never_panics]`・`#[unconfined]` の違いを区別できる
> - Plain Rattle では通常の四則演算 `a + b` であっても **証明義務（Proof Obligation）** が発生する理由を知る
> - [`exercises/step02_contracts/`](../exercises/step02_contracts/) で実際に契約と仕様を書く

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | 契約（Contract） | 関数の事前条件（`requires`）と事後条件（`ensures`）による仕様宣言 |
> | 事前条件（Precondition / `requires`） | 呼び出し側がコンパイル時に証明すべき前提条件 |
> | 事後条件（Postcondition / `ensures`） | 関数側が終了時に保証する結果条件 |
> | 全域性（Totality / `#[total]`） | パニックせず、必ず有限ステップで終了する（停止性 / Termination）性質 |
> | 証明義務（Proof Obligation） | コンパイラが安全・仕様準拠の裏付けとして要求する検証項目 |

---

## 1. 契約（Contract）における呼び出し側と関数側の責任分担

公式ガイド（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L52)）は契約を端的にこう定義しています。

> **契約は、関数が前提とすること（仮定）と、保証することを述べたものです。**
>
> 原文（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L52)）：*"A contract states what a function assumes and what it guarantees."*

他言語の実行時アサーション（`assert`）と違い、Rattle の契約は**コンパイル時の静的証明**として強制されます。

![関数との約束ごと（契約）の責任分担](../assets/step02-contract-flow.svg)

- **`requires { P }`（事前条件 / Precondition）**
  - **呼び出し側（Caller）の義務**。呼び出し元のコンテキストから `P` が成り立つことをコンパイル時に証明できなければエラーになります。
  - 実行時（Runtime）のチェックコードは一切生成されません。
- **`ensures { Q }`（事後条件 / Postcondition）**
  - **関数側（Callee）の保証**。`requires` が満たされた状態で呼ばれたら、終了時に必ず `Q` が成立することを関数側が証明します。
  - 戻り値は予約名 **`result`** で参照します。

---

## 2. 公式の最小例 `max` を 1 行ずつ読む

[`examples/step02_max/src/lib.rt`](../examples/step02_max/src/lib.rt)（原典：[`rattle/docs/GUIDE.md#L50`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L50) / [`rattle/tests/programs/separate/a/`](https://github.com/anthropics/rattle/tree/main/rattle/tests/programs/separate/a)）を見てみましょう。

```rust
#[total]
pub fn max(x: u8, y: u8) -> u8
    ensures { result ≡ specs.larger x y }
{
    if x < y { y } else { x }
}
```

### 1 行ずつの解説

1. **`#[total]`（全域性 / Totality）**：この関数は「絶対にパニック（Panic）しない」かつ「必ず終了する（無限ループしない）」ことを宣言します。
2. **`pub fn max(x: u8, y: u8) -> u8`**：Rust と同一の関数シグネチャ（Function Signature）です。`u8` は符号なし 8 ビット整数（0〜255）。
3. **`ensures { result ≡ specs.larger x y }`**：「戻り値 `result` が仕様 `specs.larger x y` と等しい（`≡`）」という事後条件です。
   - `{ ... }` 内は **AnTT の論理式** で記述され、コンパイル後のバイナリには残りません。
   - **構文ルール①：関数適用はスペース区切り（カッコ不要）**
     Rust の `specs::larger(x, y)` に相当する呼び出しは、AnTT（ML / Haskell / Agda 系構文）では `specs.larger x y` と書きます。
   - **構文ルール②：演算子の前後は必ずスペースを空ける**
     `x+y` は 1 つの識別子として解釈されます。必ず `x + y`、`result ≡ ...` のようにスペースを入れてください。
   - **構文ルール③：契約内では Rattle の型が数学の値として扱われる**
     `u8` や `usize` は自然数（Natural Number, `ℕ`）として、`Vec<T>` はリスト（`List`）として扱われます。

対応する仕様 [`examples/step02_max/specs/Lib.antt`](../examples/step02_max/specs/Lib.antt) は次の 5 行です。

```text
from Prim.Native.Nat use ℕ
from native.Bool use ltb
from std.Bool use cond

abbrev pub larger : ℕ → ℕ → ℕ
larger x y = cond (ltb x y) y x
```

- `ltb x y`：`x < y` を `Bool` で返す関数（less than boolean）。
- `cond b t f`：`if b { t } else { f }` に相当する条件分岐関数。
- `abbrev`（Abbreviation）：証明のときに中身を展開して計算できるようにする目印（通常の定義はデフォルトでは展開されません）。

---

## 3. 関数の性質を制御する 4 つの属性（Attribute）

Rattle では `requires` / `ensures` に加え、パニック可否・停止性・I/O 可否を関数属性で明示的に管理します（参照：[`rattle/docs/GUIDE.md#L86`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L86) / [`rattle/docs/REFERENCE.md#L96`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L96)）。

| 属性 | パニックしない？ | 必ず終了する？ | `println!` 等の I/O | 主な用途 |
| :--- | :---: | :---: | :---: | :--- |
| （指定なし） | しうる | 無限ループしうる | 原則不可 | 未定義動作（Undefined Behavior）がないことだけ保証したい場合 |
| `#[never_panics]` | **◎ しない** | 無限ループしうる | 原則不可 | イベントループやサーバー待機など、終了しないが落ちてはいけない処理 |
| `#[total]` | **◎ しない** | **◎ 必ず終わる** | **✕ 不可** | 純粋な計算・アルゴリズム・データ構造操作（最も基本） |
| `#[unconfined]` | しうる | 終了・中断しうる | **◎ 何でも可** | `println!` やプロセス終了を伴う `main` 関数など |

<details><summary>もっと詳しく（読み飛ばして OK）：クレート既定属性とリソース枯渇</summary>

- クレート（Crate）全体のデフォルトを `#![total]` や `#![never_panics]` に設定することもできます。個別の関数だけ除外したい場合は `#[partial]` を付けます。
- なお、`#[total]` を付けてもスタックオーバーフロー（Stack Overflow：`SIGTRAP`）や通常のヒープ（Heap）枯渇によるアボート（Abort）は除外されません。信頼ベース（Trusted Computing Base / TCB）の境界は [Step 7](./step07-x86-and-workflow.md) で解説します。

</details>

---

## 4. 契約でよく使う論理記号と数値の書き方

`requires { ... }` / `ensures { ... }` 内では AnTT の記法を使うため、Rust 本体の `&&` / `||` / `==` とは記号が異なります（参照：[`rattle/docs/GUIDE.md#L71`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L71) / [`rattle/docs/REFERENCE.md#L113`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L113)）。

| 意味 | Rust 本体 | Rattle の契約（AnTT） | 例 |
| :--- | :---: | :---: | :--- |
| 等しい（Equality） | `==` | `≡` | `result ≡ x + y` |
| かつ（AND） | `&&` | `×` | `(lo ≤ result) × (result ≤ hi)` |
| または（OR） | `\|\|` | `⊎` | `(result ≡ x) ⊎ (result ≡ y)` |
| ならば（IMPLIES） | — | `→` | `x < y → result ≡ y` |
| 符号なし整数（`u8` 等） | `u8` | `ℕ`（自然数 / Natural Number） | `x + y < 256` |
| 符号付き整数（`i32` 等） | `i32` | `ℤ`（専用演算子を使用） | `x <ℤ pos 100`、`pos 0 -ℤ pos 5` |

---

## 5. Plain Rattle の特徴：「ただの `a + b`」でも証明義務が生まれる

通常の Rust では、`u8` の加算 `a + b` が 255 を超えると、デバッグビルド（Debug Build）ではパニックし、リリースビルド（Release Build）ではラップアラウンド（Wrap-around：折り返し）します。

一方、Plain Rattle には**実行時のオーバーフローチェックが存在しません**。その代わり、**演算子や添字を使うたびに「安全であること」をコンパイル時に証明する義務（証明義務 / Proof Obligation）**が発生します（参照：[`rattle/docs/GUIDE.md#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)）。

| 書いたコード | コンパイラが要求する証明義務（Proof Obligation） |
| :--- | :--- |
| `a + b`, `a - b`, `a * b`, `-a` | オーバーフロー（Overflow）およびアンダーフロー（Underflow）しないこと |
| `a / b`, `a % b` | `b ≠ 0` であること、かつ商がオーバーフローしないこと（例：`i8::MIN / -1`） |
| `a << n`, `a >> n` | `n` が `0` 以上かつ `a` のビット幅未満であること |
| `a[i]` | `i` が配列・スライスの範囲内であること |
| `n as u8` | 変換後の型の表現範囲に収まること（`0 ≤ n < 256`） |
| `f32` / `f64` の演算 | 結果が `NaN` にならないこと |

たとえば次の関数はコンパイルが通りません。

```rust
// ❌ これだけではコンパイル（証明）が通らない
#[total]
pub fn add_u8(a: u8, b: u8) -> u8
    ensures { result ≡ a + b }
{
    a + b // ← a=200, b=100 のとき 300 > 255 でオーバーフロー！証明不能！
}
```

これを安全に通すには、**`requires` で呼び出し側に事前条件を課します**。

```rust
// ✅ 呼び出し側が a + b < 256 を証明すれば、本体は安全＆ゼロコスト
#[total]
pub fn add_u8(a: u8, b: u8) -> u8
    requires { a + b < 256 }
    ensures { result ≡ a + b }
{
    a + b
}
```

事前条件 `a + b < 256` があるため、本体では実行時オーバーフローチェックを一切入れずに安全性を保証できます（ゼロコスト / Zero-Cost）。

> 💡 **補足**：意図的に折り返し演算を行いたい場合は `wrapping_add` などを使います（[`GUIDE.md#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)）。また、複数の証明義務で共通の中間事実を使いたい場合は、関数本体に `prove! { left + right < 256 };` と書くことで実行されない証明ヒント（補題）を挟めます（参照：[`GUIDE.md#L171`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L171)）。

---

## 6. 証明に失敗したとき、Rattle はどう止めるのか？

「証明が通らない」とき、コンパイラは単に失敗するだけでなく **「どの証明ゴールが未解決（open goal）で残ったか」「その地点で何の事実（`known.*`）が使えて、どの反例で崩れるか」** を出力します（参照：[`rattle/compiler/proving/derivation/README.md#L44`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L44)・[`skills/rattle/SKILL.md`](https://github.com/anthropics/rattle/blob/main/skills/rattle/SKILL.md)）。

### ① 事前条件や分岐を間違えたときの未解決ゴールと反例

- 上の `add_u8` で `requires { a + b < 256 }` を書き忘れると、加算に対する **`overflow_add-...`** ゴール（`a + b < 256`）が未解決のまま残り、`omega` / `grind_qf` はゴールを破る具体的な値（例：`a = 255, b = 1` など）とともに `"The goal does not follow"` と拒否します。
- `max(x, y)` の `if x < y` の中身を誤って `{ x } else { y }` と逆に実装した場合も、`returns` ゴール（`result ≡ specs.larger x y`）が `x = 0, y = 1` などの反例で失敗し、ビルド自体が止まります。

### ② 契約句で Rust の癖を書いたときに出る実際のエラー

`requires { ... }` / `ensures { ... }` の中身は Rust ではなく AnTT として解釈されるため、Rust の書き方を持ち込むと特有の型エラーになります（参照：[`skills/rattle/references/errors.md`](https://github.com/anthropics/rattle/blob/main/skills/rattle/references/errors.md)）。

| やりがちな書き方 | 実際に出るエラーの要旨 | 原因と正しい書き方 |
| :--- | :--- | :--- |
| `specs.larger(x, y)` | `a tuple is checked against ℕ` | `(x, y)` が 1 個のタプル引数と解釈される → **`specs.larger x y`** |
| `xs.len()` | `expected an expression, found )` | メソッド呼び出し構文 `()` はない → **`length xs.now`** |
| `ensures { is_ok }`（`bool` 値） | `expected type Type ?ℓ0, but this has type Bool` | `Bool` は命題（型）ではない → **`ensures { is_ok ≡ true }`** |
| `x+y` / `a<=b` | 未定義識別子エラー（`Scope`） | スペースなしは 1 単語扱い、ASCII `<=` は非対応 → **`x + y`** / **`a ≤ b`** |

---

## ✏️ Step 2 演習：契約を書いてみよう

> ※ 以下の演習は、公式構文に沿って本教材で独自作成した学習用課題です（`midpoint` の `prove!` 構文は [`GUIDE.md#L171`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L171) の例を参考にしています）。

ブラウザで読んでいる場合は、画面下のボタンまたはナビの **「✏️ 演習」タブ** からその場で編集・採点できます。ローカル環境では [`exercises/step02_contracts/src/lib.rt`](../exercises/step02_contracts/src/lib.rt) と [`exercises/step02_contracts/specs/Lib.antt`](../exercises/step02_contracts/specs/Lib.antt) の `TODO` を埋めてください。

1. **`safe_sub(a: u8, b: u8) -> u8`**：アンダーフローしない引き算（`requires` と `ensures` を書く）
2. **`midpoint(a: u8, b: u8) -> u8`**：`a / 2 + b / 2` がオーバーフローしないことを `prove!` を使って示す
3. **`clamp(x: u8, lo: u8, hi: u8) -> u8`**：`x` を `[lo, hi]` の範囲に収める関数（`requires` と `ensures`、および `specs/Lib.antt` の仕様定義）

<details>
<summary>ローカル CLI でセルフチェックする場合のコマンド</summary>

```sh
# macOS / Linux（Windows は python3 → python）
python3 scripts/check_exercises.py --step 2
```

</details>

---

### 📚 このステップの公式参照元
- [`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)（契約と `max` 例 `#L50-L71`・4 属性 `#L86`・`prove!` `#L171`・演算子の証明義務 `#L197`）
- [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md)（契約構文・符号付き整数 `ℤ` `#L96-L113`）
- [`rattle/compiler/proving/derivation/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L44)（`overflow_add` / `in_bounds` 等のゴール命名規則）
- [`skills/rattle/references/errors.md`](https://github.com/anthropics/rattle/blob/main/skills/rattle/references/errors.md)（契約句での典型エラーと対処表）

⬅️ 前へ：[Step 1：コード・仕様・証明を 3 フォルダに分ける理由](./step01-project-structure.md) ｜ ➡️ 次へ：[Step 3：配列の境界チェックをゼロコスト化する（`.now` と `Vec::at`）](./step03-memory-safety.md)
