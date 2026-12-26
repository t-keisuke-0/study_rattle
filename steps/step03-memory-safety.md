# Step 3：配列の境界チェックをゼロコスト化する（`.now` と `Vec::at`）

> 🎯 **このステップのゴール**
> - 配列・スライスの境界チェックを実行時からコンパイル時証明へ移す **ゼロコスト安全性（Zero-Cost Safety）** の仕組みを理解する
> - 不変参照（`&T`）の中身を契約で参照するための **`.now`** の使い方を掴む
> - 公式 README の代表例 `Vec::at` を読み解き、Rattle における **`unsafe` の検証** の意味を知る
> - [`exercises/step03_safe_slice/`](../exercises/step03_safe_slice/) でスライス関数の契約を書く

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | ゼロコスト安全性（Zero-Cost Safety） | 安全性をコンパイル時に証明し、実行時チェックのオーバーヘッドを 0 にすること |
> | 不変参照（Immutable Reference / `&T`） | Rust / Rattle でデータの所有権を移さず読み取り専用で借りる参照 |
> | `.now` | 契約内で、不変参照（`&T`）が指している現在の値を取得する記法 |
> | スライス（Slice / `&[T]`） | 配列や `Vec` の連続領域（全体または一部）への読み取り専用ビュー（ポインタ＋長さ） |
> | 検証付き `unsafe` | Rattle では `unsafe` ブロックも証明義務の対象となり、機械的に安全性が検証される |

---

## 1. 通常の Rust と Rattle で、配列アクセスのコストはどう変わるか？

通常の Rust で `vec[i]` と書くと、範囲外アクセス（Out-of-Bounds Access）によるメモリ破壊を防ぐため、**実行時に毎回 `if i >= vec.len() { panic!(); }` という境界チェック（Bounds Check）** が挿入されます（コンパイラの最適化で消せる場合を除く）。

一方、Rattle の検証付きビルドでは **「`i < length` であること」をコンパイル時の証明で保証** します。そのため、実行時の境界チェック分岐を完全に省いた高速なコードを生成しても、範囲外アクセスによる未定義動作やパニックを静的に防げます。

<details><summary>もっと詳しく（読み飛ばして OK）：保証の対象外</summary>

スタック枯渇（Stack Overflow / Stack Exhaustion）など、Rattle の信頼ベース（Trusted Computing Base / TCB）の前提外となるリソース枯渇によるアボートは、通常の契約の保証対象外です（詳細は [Step 7](./step07-x86-and-workflow.md)）。

</details>

![通常の Rust と Rattle の配列境界チェックの違い](../assets/step03-bounds-check.svg)

---

## 2. 公式 README の代表例 `Vec::at` を解剖する

[`examples/step03_safe_vec/src/lib.rt`](../examples/step03_safe_vec/src/lib.rt)（出典：[`anthropics/rattle` の `README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L26-L36)）を見てみましょう。公式 [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L26) ではこの例を次のように紹介しています。

> **Rattle の関数には、AnTT で書いた `requires` と `ensures` の契約を付けます。たとえばこの `Vec` の要素取り出し関数には境界チェックがありません。呼び出す側がそれぞれ「インデックスが範囲内である」ことを証明するからです。**
>
> 原文（[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L26)）：*"Rattle functions are annotated with `requires` and `ensures` contracts, which are expressed in AnTT. For example, this accessor of a `Vec` has no bounds check, since each caller proves that the index is in bounds."*

```rust
#[total]
pub fn at(&self, index: usize) -> &T
    requires { index < length self.now }
    ensures { specs.IsAt self.now index result.now }
{
    unsafe { &*self.buffer.as_ptr().add(index) }
}
```

### 4 つの重要ポイント

1. **なぜ `self` ではなく `self.now` と書くのか？**
   - 引数 `&self`（`&Self` 型）や戻り値 `&T` は、値そのものではなく**参照（ポインタ）**です。
   - 契約の世界では「参照（場所）そのもの」と「**その参照が現在指している値**」を明確に区別します。
   - 読み取り専用の不変参照（`&T`）から中身を取り出す記法が **`.now`** です。戻り値も `&T` なので、`ensures` では **`result.now`** を使います。

2. **`length self.now`**
   - 契約内では、`Vec<T>` やスライス `&[T]` は数学の **リスト（`List T`）** として表現されます。
   - `requires { index < length self.now }` は、呼び出し側に「`index` が現在の要素数未満であること」の証明を義務付ける事前条件（Precondition）です。

3. **`specs.IsAt self.now index result.now`**
   - 「リスト `self.now` の `index` 番目の要素が `result.now` である」ことを表す述語（Predicate）です。
   - これにより、呼び出し側は「任意の `T` ではなく、まさに `index` 番目の要素が返った」という事実を後続の証明にそのまま引き継げます。

4. **Rust の `unsafe` と Rattle の `unsafe` の決定的な違い**
   - Rust の `unsafe` は「借用チェッカー（Borrow Checker）では検証できないので、安全性の責任を人間が引き受ける」という宣言です。
   - 一方、**Rattle の `unsafe` ブロックはプログラム論理（Program Logic）による機械検証の対象**です。公式 [`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L8) でも次のように明言されています。
     > **`unsafe` ブロックも他のコードと同じように検証されるため、外部言語のコードを含まない検証済みプログラムには未定義動作がありません。**
     >
     > 原文（[`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L8)）：*"`unsafe` blocks are verified along with everything else, so a verified program without foreign code has no undefined behavior."*
   - `requires` で `index < length self.now` が保証されているため、`.as_ptr().add(index)` のポインタ演算が確保済みバッファ内に収まることを数学的に証明できるのです。

---

## 3. スライス `&[T]` と安全な添字・部分スライス

通常のアプリケーションコードで `unsafe` を書く必要はありません。スライスへの添字アクセス `slice[i]` や部分スライス `&slice[i..j]` にも同じ証明義務の仕組みが組み込まれています（参照：[`rattle/docs/GUIDE.md#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)／下の `get_byte` は公式ルールに沿った学習用サンプルです）。

```rust
#[total]
pub fn get_byte(bytes: &[u8], i: usize) -> u8
    requires { i < length bytes.now }
    ensures { specs.IsAt bytes.now i result }
{
    bytes[i]
}
```

- `bytes` は `&[u8]`（参照）なので契約では `bytes.now`（型は `List ℕ`）として参照します。
- 戻り値は `u8`（参照ではなく値そのもの）なので、`.now` を付けずに `result` と書きます。
- コンパイラ内部では `bytes[i]` から `get_elem? bytes.now i ≡ Some v`（`native.List`）という事実が生成されます。`specs/Lib.antt` で `IsAt xs i x = get_elem? xs i ≡ some x`（`abbrev`）と定義しておけば、`specs.IsAt bytes.now i result` と簡潔に書けて自動タクティクも中身を展開できます。
- `requires { i < length bytes.now }` を忘れると、`bytes[i]` の箇所で境界ゴール（`in_bounds-...`）を証明できずコンパイルエラーになります。

### 部分スライス `&a[i..j]` の証明義務（Proof Obligation）

`&a[i..j]` を安全に使うには、以下の証明義務を満たす必要があります（参照：[`rattle/docs/GUIDE.md#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)）。

- `i ≤ j`
- `j ≤ length a.now`
- 文字列スライス `&str` の場合は、さらに `i` と `j` が UTF-8 の文字境界（Code Point Boundary）であること

---

## ✏️ Step 3 演習：安全なスライス関数の契約を書く

> ※ 以下の演習は、公式の境界証明ルールに沿って作成した学習用課題です（`specs/Lib.antt` の `IsAt` もクレート内に同梱しています）。

ブラウザ版では下のボタンまたは **「✏️ 演習」タブ** から、ローカルでは [`exercises/step03_safe_slice/src/lib.rt`](../exercises/step03_safe_slice/src/lib.rt) を開いて `TODO` を埋めてください。

1. **`first(xs: &[u8]) -> u8`**：空でないスライスの先頭要素（`xs[0]`）を返す関数の契約
2. **`last(xs: &[u8]) -> u8`**：空でないスライスの末尾要素（`xs[xs.len() - 1]`）を返す関数の契約（`xs.len() - 1` のアンダーフロー / Underflow も同時に防止）
3. **`subslice(xs: &[u8], start: usize, end: usize) -> &[u8]`**：`&xs[start..end]` を安全に返す関数の `requires` と `ensures`（返却スライスの長さ保証）

<details>
<summary>ローカル CLI でセルフチェックする場合のコマンド</summary>

```sh
# macOS / Linux（Windows は python3 → python）
python3 scripts/check_exercises.py --step 3
```

</details>

---

### 📚 このステップの公式参照元
- [`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L26-L36)（`Vec::at` の契約と境界チェック省略）
- [`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L8)（`unsafe` ブロックの検証）
- [`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L99)（`.now` の説明）・[`#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)（`a[i]`・`&a[i..j]`・UTF-8 文字境界の証明義務）

⬅️ 前へ：[Step 2：契約プログラミングの基本（`#[total]`・`requires`・`ensures`）](./step02-contracts.md) ｜ ➡️ 次へ：[Step 4：状態変更（`&mut`）の契約と型の不変条件（`.old`/`.new`・`ghost`・線形型）](./step04-mutable-state.md)
