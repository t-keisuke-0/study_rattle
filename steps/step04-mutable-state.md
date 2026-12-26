# Step 4：状態変更（`&mut`）の契約と型の不変条件（`.old`/`.new`・`ghost`・線形型）

> 🎯 **このステップのゴール**
> - 可変参照（`&mut T`）を取る関数で、変更前の値（`.old`）と変更後の値（`.new`）の関係を契約として記述できる
> - `ghost` フィールドと `impl Model` を使って、構造体に **型不変条件（Type Invariant）** を持たせる設計を学ぶ
> - Rust との重要な違いである **線形型（Linear Type）デフォルト** と `#[derive(Drop)]` の役割を理解する
> - [`exercises/step04_invariants/`](../exercises/step04_invariants/) で不変条件と `&mut` の契約を書く

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | 可変参照（Mutable Reference / `&mut T`） | Rust / Rattle で書き換え権限つきで借りる参照（同時に 1 か所だけ） |
> | `.old` / `.new` | 契約内で `&mut` 引数の「呼び出し前の値」と「借用終了後の値」を参照する記法 |
> | ゴースト（Ghost / `ghost`） | 証明のためだけに存在し、コンパイル後バイナリから完全に消えるフィールドや型 |
> | 型不変条件（Type Invariant） | ある型のすべての値が常に満たすことをコンパイラが強制する制約 |
> | 線形型（Linear Type） | 値がちょうど 1 回消費されることを要求する型（暗黙の破棄を禁止） |

---

## 1. 可変参照（`&mut`）の契約：`.old` と `.new`

Step 3 の不変参照（Immutable Reference / `&T`）は中身が変わらないため、`.now` だけで契約を記述できました。
一方、中身を書き換える **可変参照（Mutable Reference / `&mut T`）** では、変更前後の関係を書く必要があります。公式ガイド（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L99)）はこれを次のように説明しています。

> **参照には、値の変化を表す方法が必要です。`&` では `x.now` が指し示す先の値を表します。`&mut` では `x.old` が呼び出し前の値、`x.new` が借用が終わったときの値を表します。**
>
> 原文（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L99)）：*"References need a way to talk about change. For a `&`, `x.now` is the value that it points to. For a `&mut`, `x.old` is the value before the call and `x.new` is the value when the borrow ends."*

![可変参照 &mut の .old と .new の関係](../assets/step04-old-new.svg)

公式ガイド（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L99-L104)）にある `Vec::push` の契約を見てみましょう。

```rust
pub fn push(&mut self, value: T)
    ensures { self.new ≡ self.old ++ [ value ] }
```

- `self.old`：呼び出し時点の `self` のリスト
- `self.new`：借用終了時点（関数リターン後）の `self` のリスト
- `++`：リスト結合演算子
- **`[ value ]`**：1 要素リスト
  - ⚠️ AnTT の字句ルールにより、**`[` と `]` の内側には必ずスペースを入れます**（`[value]` は単一の識別子とみなされます。参照：[`antt/docs/primer.md#L359`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L359)）。

同様に、`Stack::pop`（[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L273-L281)）の契約は次のように簡潔に書けます。

```rust
pub fn pop(&mut self) -> T
    requires { 0 < length self.old }
    ensures { self.old ≡ self.new ++ [ result ] }
{
    self.len -= 1;
    self.slots[self.len].take()
}
```

`requires` で空でないことを要求し、`ensures` で「元のリスト ＝ 取り出し後のリストの末尾に `result` を足したもの」と 1 行で仕様を言い切っています。

---

## 2. 型に制約を焼き込む：`ghost` フィールドと `impl Model`

たとえば「偶数のみを受け取る」関数群がある場合、すべての関数に `requires { n % 2 ≡ 0 }` を重複記述するのは冗長で保守性も落ちます。
Rattle では、**構造体（Struct）自身に「すべての値が常に満たすべき制約」を不変条件（Type Invariant）として持たせる**ことができます。公式ガイド（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L112)）の定義を見てみましょう。

> **型にも契約を持たせられます。不変条件とは、検証済みコードがその型のすべての値について常に保ち続ける事実のことであり、モデルとは、契約の中でその型の代わりとなる数学的な値のことです。**
>
> 原文（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L112)）：*"Types can have contracts too. An invariant is a fact that verified code keeps true for every value of a type, and a model is the mathematical value that stands for it in contracts."*

公式ガイドの `Even` 構造体（[`examples/step04_even_and_stack/src/lib.rt`](../examples/step04_even_and_stack/src/lib.rt)）を見てみましょう。

```rust
use std::marker::Model;

#[derive(Drop)]
pub struct Even {
    n: u8,
    ghost even: { n % 2 ≡ 0 },
}

impl Model for Even {
    ghost Value = { ℕ };
    ghost Even = { λ n. n };
}

impl Even {
    #[total]
    pub fn new() -> Even
        ensures { result ≡ 0 }
    {
        Even { n: 0 }
    }
}
```

### 2 つの重要な仕組み

1. **`ghost even: { n % 2 ≡ 0 }`（ゴーストフィールド / Ghost Field ＝ 型不変条件）**
   - `ghost` フィールドは検証専用であり、TypeScript の型注釈が実行時に消えるのと同じように、**バイナリや実行時メモリには 1 バイトも残りません**。
   - `Even` を構築・更新するたびに、コンパイラは `n % 2 ≡ 0` の成立を **証明義務（Proof Obligation）** として要求します。
   - その見返りとして、`Even` を受け取った関数は事前条件なしで `n % 2 ≡ 0` を既知の事実として利用できます。

2. **`impl Model for Even`（モデル定義 / Model）**
   - 契約内で `Even` 型をどの数学的値として見せるかを定義します。
   - `ghost Value = { ℕ };` → 契約中では自然数（Natural Number, `ℕ`）として扱う。
   - `ghost Even = { λ n. n };` → フィールド `n` の値をそのまま返す（`λ n. n` は受け取った値をそのまま返す関数）。
   - これにより、内部フィールド名 `n` を外部契約にさらさずに **`ensures { result ≡ 0 }`** とすっきり書けます。

<details>
<summary>もっと詳しく（読み飛ばして OK）：<code>Seen&lt;T&gt;</code> による過去の値の記録</summary>

「初期値を超えないカウントダウン」のように、初期値（過去の値）を不変条件で参照したい場合は `std::cell::Seen<u32>` を使います（参照：[`rattle/docs/REFERENCE.md#L286`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L286)）。実行時サイズは 0 バイトです。

```rust
#[derive(Drop)]
pub struct Countdown {
    start: Seen<u32>,
    left: u32,
    ghost within: { left ≤ start.1 },
}
```

</details>

---

## 3. Rust との重要な違い：Rattle はデフォルトが「線形型（Linear Type）」

上の `Even` にわざわざ `#[derive(Drop)]` が付いている点に注目してください。
通常の Rust では、値はスコープ（Scope）を抜けると暗黙に破棄されます（アフィン型 / Affine Type）。
これに対し **Rattle のデフォルトは線形型（Linear Type）であり、値はちょうど 1 回明示的に消費しないとコンパイルエラー**になります（参照：[`rattle/docs/GUIDE.md#L213`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L213)）。

| 分類 | 振る舞い | 指定方法 |
| :--- | :--- | :--- |
| **線形型（Linear Type）** | **Rattle のデフォルト。** 明示的に消費せずにスコープを抜けることをコンパイル時に禁止する | 指定なし |
| **`Drop`（アフィン型 / Affine Type）** | Rust と同じ。スコープ終了時に自動破棄（デストラクタ / Destructor の実行も可） | `#[derive(Drop)]` または `fn drop(&mut self)` |
| **`Copy`** | 暗黙コピー可能かつ暗黙破棄可能（`u8`、`bool` 等） | `#[derive(Copy, Clone)]` 等 |

**線形型の実用的なメリット：**
ファイルハンドルのクローズ漏れ、ロックの解放漏れ、トランザクションのコミット／ロールバック漏れといった「必ず後処理すべきリソース」の扱い忘れを、コンパイルエラーとして防げます。

通常のデータ構造として Rust と同じ感覚で自動破棄を許したい場合は、`#[derive(Drop)]` を明示してください。

---

## ✏️ Step 4 演習：型不変条件と `&mut` の契約を書く

> ※ 以下の演習は、公式の不変条件・`&mut` 契約・線形型のルールに沿って作成した学習用課題です。

ブラウザ版では下のボタンまたは **「✏️ 演習」タブ** から、ローカルでは [`exercises/step04_invariants/src/lib.rt`](../exercises/step04_invariants/src/lib.rt) を開いて `TODO` を埋めてください。2 つの対照的な設計パターンを扱います。

1. **`BoundedCounter`（`impl Model` なし・`pub` フィールド版：値が上限 `max` 以下に収まるカウンター）**
   - `#[derive(Drop)]` を付与し、`ghost` フィールドで型不変条件 `count ≤ max` を宣言する
   - `increment(&mut self)` に `requires { self.old.count < self.old.max }` と `ensures { (self.new.count ≡ self.old.count + 1) × (self.new.max ≡ self.old.max) }` を記述する
   - 💡 **Rattle ならではのポイント**：`impl Model` を使わずに公開契約や他クレートへ不変条件を見せる場合はフィールドを `pub` にします（非公開フィールドの不変条件は他クレートから隠蔽されます。参照：[`statements/README.md#invariants`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/statements/README.md#invariants)）。通常の Rust だと `pub` フィールドは外部から不正値で壊される懸念がありますが、**Rattle ではフィールドへの直接代入にも `ghost` 不変条件の証明義務が課されるため、`count > max` になる書き込み自体がコンパイルエラーになります**。
2. **`Wallet`（非公開フィールド `cents` ＋ `impl Model` 版：内部表現を隠蔽する残高構造体）**
   - `deposit(&mut self, amount: u64)`：オーバーフロー（`2 ^ 64`）防止の `requires` と残高加算の `ensures`
   - `withdraw(&mut self, amount: u64)`：残高不足（アンダーフロー）防止の `requires` と残高減算の `ensures`

<details>
<summary>ローカル CLI でセルフチェックする場合のコマンド</summary>

```sh
# macOS / Linux（Windows は python3 → python）
python3 scripts/check_exercises.py --step 4
```

</details>

---

### 📚 このステップの公式参照元
- [`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)（`.old`/`.new` と `Vec::push` `#L99`・`Even` 不変条件と `impl Model` `#L110-L112`・線形型デフォルト / `Drop` / `Copy` `#L213`）
- [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md)（`Stack::pop` `#L273-L281`・`Seen<T>` `#L286`）
- [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L359)（リスト `[ value ]` のスペース規約）

⬅️ 前へ：[Step 3：配列の境界チェックをゼロコスト化する（`.now` と `Vec::at`）](./step03-memory-safety.md) ｜ ➡️ 次へ：[Step 5：ループの証明（ループ不変条件と停止性の尺度）](./step05-loops-and-invariants.md)
