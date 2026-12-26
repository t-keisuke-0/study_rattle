# Step 5：ループの証明（ループ不変条件と停止性の尺度）

> 🎯 **このステップのゴール**
> - ループ検証で **ループ不変条件（Loop Invariant）** が必要になる理由と、確認する 3 フェーズ（初期化・保存・終了）を理解する
> - 公式リファレンスの例 `count_above` と `proofs/Invariants.antt` を読み解ける
> - `#[total]` 関数内の `while` ループや再帰で必須となる **停止性の尺度（Termination Measure）** の書き方を学び、[`exercises/step05_loop_invariant/`](../exercises/step05_loop_invariant/) を解く

> 📘 **このステップで押さえるキーワード**
> | 用語（英語の原語） | 意味 |
> | :--- | :--- |
> | ループ不変条件（Loop Invariant） | ループの各反復の開始・終了時点で常に成り立ち続ける述語 |
> | 数学的帰納法（Mathematical Induction） | 基底（0 回目）と帰納ステップ（k→k+1 回目）から任意回数の成立を導く証明法 |
> | 停止性（Termination） | ループや再帰が無限に続かず、必ず有限回で終了する性質 |
> | 停止性の尺度（Termination Measure） | 1 反復ごとに厳密に減少する自然数（`ℕ`）等の量。無限ループ不可能性の根拠 |

---

## 1. なぜループだけは不変条件のヒントが必要なのか？

`if` 分岐なら `true` / `false` の 2 パスを辿れば網羅できますが、`for` / `while` ループは実行時の入力長に応じて 0 回にも 100 万回にもなりえます。コンパイラがすべての反復回数を展開して検証することはできません。

そこで形式検証では、**数学的帰納法（Mathematical Induction）** に基づいて「ループの毎周で保たれる性質（**ループ不変条件 / Loop Invariant** `I`）」を与え、次の 3 つを検証します。

![ループ不変条件で確かめる 3 つの場面](../assets/step05-loop-induction.svg)

1. **初期化（Base case）**：ループ突入直前に `I` が成立する
2. **保存（Inductive step）**：ある反復の開始時に `I` が成立するなら、本体を 1 回実行した後も `I` が成立する
3. **終了（Postcondition）**：`I` と「ループ終了条件」を組み合わせることで、関数の `ensures` が導かれる

---

## 2. 公式リファレンス例 `count_above` を解剖する

公式リファレンス（[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L338-L382)）に掲載されている実動例を確認しましょう（一式は [`examples/step05_count_above/`](../examples/step05_count_above/) に収録）。

### ① 仕様定義（`specs/Lib.antt`）

リスト中で `limit` より大きい要素の個数を数える仕様を、素直な再帰（Recursion）で簡潔に定義します。

```text
from Prim.Native.Nat use ℕ, ◌+◌
from native.Bool use ltb
from std.List use List, [], ◌∷◌
from std.Bool use cond

abbrev pub above : ℕ → List ℕ → ℕ
above _ [] = 0
above limit (x ∷ rest) = cond (ltb limit x) 1 0 + above limit rest
```

- 空リスト `[]` は `0`。
- 先頭 `x` と残り `rest`（`x ∷ rest`）に分解し、`limit < x` なら `1`、そうでなければ `0` を `above limit rest` に加算します。

### ② 実装と契約（`src/lib.rt`。※ `examples/` 用に `pub` を付与）

```rust
#[total]
pub fn count_above(readings: &[u32], limit: u32) -> usize
    ensures { result ≡ specs.above limit readings.now }
{
    let mut count = 0;
    for &x in readings {
        if x > limit {
            count += 1;
        }
    }
    count
}
```

注目すべき点は、**`src/lib.rt` のループ本体に不変条件アノテーションを一切書かない**ことです。
Rattle では実装の可読性を保つため、ループ不変条件を `proofs/Invariants.antt` へ分離します。公式リファレンス（[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L330)）の記述を確認しましょう。

> **ループの不変条件は `proofs/Invariants.antt` に書きます。ループが必ず終わる必要があるときは、減っていく尺度（measure）も一緒に書きます。**
>
> 原文（[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L330)）：*"A loop's invariant goes in `proofs/Invariants.antt`, with a decreasing measure if the loop has to end."*

### ③ ループ不変条件（`proofs/Invariants.antt`）

公式リファレンス（[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L363)）の説明：

> **ループには変数の名前が付き、`x-iterator` は残りの要素のリストです。不変条件の前半が `ensures` を導き、後半が `count` がオーバーフローしないことを示します。各証明ゴールは既定のタクティクが解きます。**
>
> 原文（[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L363)）：*"The loop is named after its variable, and `x-iterator` is the list of what is left. The first half of the invariant gives the `ensures`, and the second shows that `count` doesn't overflow. The default tactic proves each goal."*

```text
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where

from Rattle.spikes.crate.given use count_above-given
from Rattle.spikes.specs use above
from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌, ◌≤◌
from native.List use length, take
from std.Path use ◌≡◌

abbrev pub count_above {𝓁} : count_above-given {𝓁, _}
count_above = record {
  loop-x = λ now.
    (now.count + above now.limit now.x-iterator ≡ above now.limit now.readings.now)
    × (now.count + length now.x-iterator ≤ length now.readings.now);
}
```

### 不変条件の構造を読み解く

`loop-x` は `for &x in readings` の不変条件であり、引数 `now` には各反復時点のローカル変数スナップショットが入ります。
- `now.count`：処理済み要素のうち条件を満たした個数
- `now.x-iterator`：未処理の**残り要素リスト**
- `now.readings.now`：入力された**全体リスト**

不変条件は「かつ」（`×`）で結ばれた **2 つの条件** から成ります。

1. **前半（事後条件 `ensures` を導くための保存則）**

   > `処理済みカウント + 残りリスト内の該当数 ≡ 全体リスト内の該当数`

   - **初期化**：`count = 0`、`x-iterator = 全体` なので `0 + above 全体 ≡ above 全体` がそのまま成り立ちます。
   - **保存**：先頭要素が `limit` より大きければ `count` が `+1`、残り側の `above` が `-1` され、和は不変。
   - **終了**：`x-iterator = []` で `above [] = 0` となるため、`count ≡ above 全体`（＝ `ensures`）が導かれます。

2. **後半（`count += 1` のオーバーフローを防ぐ上界条件）**

   > `処理済みカウント + 残り要素数 ≤ 全体の長さ`

   - 未処理要素が 1 つ以上残っている限り `count < length readings.now ≤ usize::MAX` が言えるため、`count += 1` が絶対にオーバーフローしないことを証明できます。
   - 実務の形式検証で忘れがちな「**数値上界の補助不変条件**」の典型パターンです。

> 💡 **構文メモ**：`abbrev pub count_above ... = record { ... }` は関数 `count_above` が要求する不変条件セットをレコード（`record`）として定義しています。`λ now. ...` は `now` を引数に取るラムダ式（Lambda Expression）です。

---

## 3. 停止性（Termination）の証明：`loop-*-measure` と `*-size`

`#[total]` 関数内でループや再帰を使う場合、無限ループしないこと（**停止性 / Termination**）の証明も求められます（参照：[`rattle/docs/REFERENCE.md#L330-L332`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L330-L332) / [`rattle/compiler/proving/derivation/README.md#L39-L41`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L39-L41)）。

- **`for &x in slice` のようなイテレータループ**：イテレータの残り要素数が有限であることで終了が示されるため、原則として `loop-x-measure` を手動で書く必要はありません（参照：[`rattle/docs/REFERENCE.md#L381`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L381) / [`rattle/compiler/proving/derivation/README.md#L40`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L40)）。
- **`while index < bytes.len()` のような手動制御ループ**：`proofs/Invariants.antt` に **`loop-<変数名>-measure`** を追加します。

公式テスト [`rattle/tests/programs/vec/app/proofs/Invariants.antt`](https://github.com/anthropics/rattle/blob/main/rattle/tests/programs/vec/app/proofs/Invariants.antt#L26-L30) の例：

```text
abbrev pub impl-Node-sum {𝓁} : impl-Node-sum-given {𝓁, _}
impl-Node-sum = record {
  loop-index = λ now. now.total + sum_from now.index (children now.self.now) ≡ sum now.self.now;
  loop-index-measure = λ now. length (children now.self) - now.index;
}
```

- **`loop-index-measure`**：毎反復で**厳密に減少する自然数（`ℕ`, 0 以上）**を指定します。
  - `length - index` は `index` が 1 増えるたびに必ず 1 減少し、`0` 未満にはなれないため、有限回での終了が数学的に保証されます。
  - なお、公式リファレンスの仕様（[`rattle/docs/REFERENCE.md#L330`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L330)）として、不変条件内では `&` 参照に `.now` が必要ですが、`measure` 内では直接 `now.self` のように書けます。
- **再帰関数の場合**：同じ `proofs/Invariants.antt` に `abbrev pub <関数名>-size : ... → ℕ` を定義し、再帰呼び出しごとに値が減少することを示します（参照：[`rattle/docs/REFERENCE.md#L332`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L332)）。

---

## ✏️ Step 5 演習：ループ不変条件と停止性の尺度を書く

> ※ 以下の演習は、公式の `count_above`・`loop-*-measure`・リスト要素補題の仕様に沿って作成した学習用課題です。

ブラウザ版では下のボタンまたは **「✏️ 演習」タブ** から、ローカルでは [`exercises/step05_loop_invariant/`](../exercises/step05_loop_invariant/) の 3 ファイルを開いて `TODO` を埋めてください。

- 題材：**`count_zeros(bytes: &[u8]) -> usize`**（`for` ループ版：バイト列中の `0` の個数を数える）＋ **`count_zeros_while(bytes: &[u8]) -> usize`**（`while` ループ版：添字 `i` の不変条件と停止性尺度を記述）
1. `specs/Lib.antt`：`zeros : List ℕ → ℕ` の再帰仕様定義
2. `src/lib.rt`：`count_zeros` の `#[total]` と `ensures`、`count_zeros_while` の `ensures`
3. `proofs/Invariants.antt`：
   - `count_zeros` のループ不変条件（保存則 `×` オーバーフロー防止上界）
   - `count_zeros_while` の `loop-i` 不変条件（`drop now.i now.bytes.now` を使用）と停止性の尺度 `loop-i-measure`

> 💡 **実機証明での重要ポイント（同梱の `proofs/Lib.antt`）**：
> AnTT の自動タクティクは帰納法を自動実行しません。そのため `while` ループの添字アクセス `bytes[i]`（`get_elem?`）と先頭再帰の `zeros (drop i ...)` を結ぶには、`proofs/Lib.antt` で公式補題 `drop_next`（`drop i list ≡ x ∷ drop (i + 1) list`）および終了時用の `drop-length` / `drop_of_length-le` を `pub ruleset default_tactic = (auto, drop_next, drop-length, drop_of_length-le)` として登録しておく必要があります（クレート内に設定済みです。参照：[`skills/rattle/SKILL.md`](https://github.com/anthropics/rattle/blob/main/skills/rattle/SKILL.md)）。

<details>
<summary>ローカル CLI でセルフチェックする場合のコマンド</summary>

```sh
# macOS / Linux（Windows は python3 → python）
python3 scripts/check_exercises.py --step 5
```

</details>

---

### 📚 このステップの公式参照元
- [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md)（`proofs/Invariants.antt` と `*-size` `#L330-L332`・`count_above` 全文 `#L338-L382`）
- [`rattle/compiler/proving/derivation/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L39-L41)（`for` ループと `while` / 再帰の停止性仕様）
- [`rattle/tests/programs/vec/app/proofs/Invariants.antt`](https://github.com/anthropics/rattle/blob/main/rattle/tests/programs/vec/app/proofs/Invariants.antt#L26-L30)（`loop-index-measure` の実例）

⬅️ 前へ：[Step 4：状態変更（`&mut`）の契約と型の不変条件（`.old`/`.new`・`ghost`・線形型）](./step04-mutable-state.md) ｜ ➡️ 次へ：[Step 6：証明チェッカー AnTT 入門（依存型とパス型 `≡`）](./step06-antt-basics.md)
