# Rattle / AnTT 用語集（Glossary）

形式検証（Formal Verification）や Rattle / AnTT を学ぶ途中で知らない用語が出てきたときに参照してください。
すべての項目に **英語の原語** と **要約 → 正確な定義 → Rattle での役割** を並べており、公式ドキュメントに基づく項目には **参照元** を明記しています。

---

## 🔰 最初に押さえる 6 つの用語

| 用語（英語の原語） | 要約 | エンジニア向けのイメージ |
| :--- | :--- | :--- |
| **形式検証**（Formal Verification） | プログラムが仕様を満たすことを数学的証明で静的に検証すること | テストケースではなく、型チェックのように全入力を網羅検証 |
| **契約**（Contract） | 関数の事前条件（`requires`）と事後条件（`ensures`）の組 | 実行時 `assert` をコンパイル時証明に引き上げたもの |
| **`requires`**（事前条件 / Precondition） | 呼び出し側が満たすべき前提条件 | 関数の入口チェック（コンパイル時に証明を要求） |
| **`ensures`**（事後条件 / Postcondition） | 関数が終了時に保証する結果条件 | 戻り値や状態変更に対する静的な保証 |
| **証明**（Proof） | `requires` から `ensures` や安全性が導かれることの論理的根拠 | 型チェックを通すための根拠データ（多くは自動生成） |
| **AnTT**（証明支援系 / Proof Assistant） | 仕様と証明の記述・機械検証を担う Rattle 付属の証明チェッカー | 証明に飛躍がないかを 1 ステップずつ検証する型チェッカー |

---

## あ行

### AnTT（アント / Proof Assistant）
- **要約**：Rattle に同梱されている、Anthropic 独自の証明チェッカー（証明支援系 / Proof Assistant）です。
- **定義**：人や AI が書いた数学的な仕様と証明を型チェックし、抜け漏れやごまかしがないか自動で検証するツールです。Agda や Lean に似た構文を持ちます。
- **Rattle での役割**：`specs/*.antt` や `proofs/*.antt` を読み込み、`src/*.rt` に書かれた契約（`requires` / `ensures`）やメモリ安全性・オーバーフロー防止の証明義務を検証します。
- **参照**：[`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L7) / [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L3)

### 依存型（Dependent Types）
- **要約**：値に依存して決まる型（例：「長さ `n` のリスト」という型）を扱える型システムです。
- **定義**：通常のジェネリクス（`Vec<T>` のように型パラメータを取る）をさらに拡張し、整数値などの**実行時の値**を型の一部として表現できる仕組みです。
- **Rattle での役割**：配列インデックスが長さ未満であることや、戻り値が仕様関数と等しいことを、型チェックと証明の枠組みで静的に検証するために使われます。
- **参照**：[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L8-L23) / [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L3)

---

## か行

### クレート（Crate）
- **要約**：Rust / Rattle における 1 つのライブラリまたは実行バイナリのビルド単位です（他言語のパッケージ・モジュールに相当）。
- **Rattle での役割**：`BUILD.bazel` で `rattle_library` または `rattle_binary` として定義し、`src/`・`specs/`・`proofs/` をセットで管理します。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L7) / [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L9)

### 契約（Contract） / 契約プログラミング（Design by Contract）
- **要約**：関数の入口（`requires`）と出口（`ensures`）に書く、呼び出し側と実装側の約束です。
- **定義**：実行時アサーション（`assert!`）ではなく、コンパイル時の数学的証明としてチェックされる事前条件・事後条件・全域性（`#[total]`）などの宣言です。
- **Rattle での役割**：コードレビュー時、人間は複雑な実装本体ではなく、短い契約と `specs/`（および参照する `lemmas/`・`BUILD.bazel`）を確認することに集中できます。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L50) / [`rattle/docs/THREAT_MODEL.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#L3-L5)

> 💡 補足：この前提は、Rattle コンパイラの一部や AnTT カーネルなどの **信頼ベース（Trusted Computing Base / TCB）** が正しいことに依存します（詳細は [Step 7](../steps/step07-x86-and-workflow.md)）。

### 形式検証（Formal Verification）
- **要約**：テストで代表例を試すのではなく、数学的証明で**すべての入力パターン**について仕様準拠を静的に保証する手法です。
- **定義**：プログラムの振る舞いと仕様を形式的な論理体系で表現し、仕様を満たすことを機械検証可能な証明として構成します。
- **参照**：[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L10-L14)

### ゴースト（Ghost）
- **要約**：証明のためだけに存在し、コンパイル後のバイナリからは完全に消去される変数・フィールド・型です。
- **イメージ**：TypeScript の型注釈がトランスパイル後の JavaScript から消えるように、`ghost` フィールドや `prove!` は実行時メモリや実行速度に一切コストを残しません（0 バイト・実行時コスト 0）。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L110) / [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L210)

---

## さ行

### 所有権（Ownership） / 借用（Borrowing）
- **要約**：Rust / Rattle のメモリ管理ルールです。各値には常に 1 つの「所有者」がおり、所有権を渡さずに一時的に参照を貸し出すことを「借用」と呼びます。
- **2 種類の借用**：読み取り専用の不変参照（`&T`：複数同時に可）と、書き換え可能な可変参照（`&mut T`：同時に 1 か所のみ）。Rattle の契約では `&T` の中身を `.now`、`&mut T` の変更前後を `.old` / `.new` で参照します。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L3) / [`rattle/docs/GUIDE.md#L99`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L99)

### 事前条件（Precondition / `requires`）
- **要約**：関数を**呼び出す側**が、呼び出し前に満たす義務を負う条件です。
- **例**：`requires { index < length self.now }`（インデックスが現在の長さ未満であること）。
- **違反時**：呼び出し側が条件を満たすことを証明できない場合、コンパイルエラーになります（実行時チェックは生成されません）。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L86)

### 事後条件（Postcondition / `ensures`）
- **要約**：関数が正常にリターンした時点で必ず成り立つことを、**関数側**が保証する条件です。
- **例**：`ensures { result ≡ specs.larger x y }`（戻り値 `result` は `specs.larger x y` と等しい）。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L86)

### 仕様（Specification / `specs/`）
- **要約**：プログラムが「何を満たすべきか（What）」を数学的な関数・述語で短く定義したものです。
- **実装（Implementation / How）との違い**：実装はループ・ポインタ演算・SIMD などで高速化され複雑になりがちですが、仕様は意図がひと目で分かる簡潔な再帰定義や論理式で書きます。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L9-L17)

### 証明（Proof）
- **要約**：`requires` の仮定のもとで、安全性（メモリ安全・オーバーフローなし等）と `ensures` が必ず成り立つことの論理的根拠です。
- **Rattle での役割**：多くは自動タクティク（`auto` / `grind_qf`）が裏側で生成し、難しいケースだけ `proofs/` に手動で記述します。いずれも最終的に AnTT が機械検証します。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L145)

### 証明義務（Proof Obligation / ゴール / Goal）
- **要約**：コンパイラ（Compiler）が「ここが安全・仕様通りであることを証明せよ」と生成する検証項目のことです。
- **例**：`a + b` がオーバーフロー（Overflow）しないこと、`v[i]` が範囲外アクセス（Out-of-Bounds Access）にならないこと、戻り値が `ensures` を満たすこと。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L145) / [`rattle/docs/GUIDE.md#L197`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L197)

### ゼロコスト安全性（Zero-Cost Safety）
- **要約**：安全性をコンパイル時に証明し切ることで、実行時のチェック命令（分岐など）を省いても安全に動かせる性質です。
- **Rattle での例**：`Vec::at` は `requires { index < length self.now }` により呼び出し側が範囲内であることを証明済みのため、関数本体に実行時の境界チェックを置かずに安全なポインタ参照を実現します。
- **参照**：[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L26-L36)

### 全域性（Totality / `#[total]`）
- **要約**：「パニックしない」かつ「必ず有限ステップで終了する（停止性 / Termination）」という関数の性質です。
- **Rattle での役割**：`#[total]` を付けた関数は、コンパイラが非パニック性と停止性の両方を証明義務として要求します。ブロッキングしうるシステムコールを含む I/O は原則禁止されます。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L86) / [`rattle/docs/THREAT_MODEL.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#L7-L16)

<details>
<summary>もっと詳しく（読み飛ばして OK）：<code>#[total]</code> の例外条件</summary>

- 停止性は「スレッドが飢餓しない限り（no thread is starved）」かつ OS がランタイムの呼び出しに応答する前提です。
- スタックオーバーフロー（`SIGTRAP`）や通常のヒープ枯渇によるアボート（Abort）は、デフォルトの `#[total]` 契約では除外されません（詳細は [Step 7](../steps/step07-x86-and-workflow.md)）。

</details>

---

## た行

### タクティク（Tactic / `auto`・`grind` など）
- **要約**：定型的な証明を自動で探索・構築してくれる自動化コマンドです。
- **Rattle での役割**：`proofs/Lib.antt` で `auto` を既定タクティク（`default_tactic`）に指定しておけば、単純な算術や条件分岐の証明義務を自動で解消できます。
- **参照**：[`rattle/compiler/proving/derivation/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L76) / [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L818)

### 停止性の尺度（Termination Measure / `loop-*-measure`・`*-size`）
- **要約**：ループや再帰（Recursion）が必ず終了すること（停止性 / Termination）を示すために与える、毎ステップ厳密に減少する自然数（Natural Number, `ℕ`）などの値です。
- **仕組み**：自然数は `0` 未満になれないため、1 反復ごとに必ず減少する量（例：`length - index`）を示せば、無限ループに陥らないことが数学的に証明されます。
- **参照**：[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L330-L332) / [`rattle/compiler/proving/derivation/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/compiler/proving/derivation/README.md#L39-L41)

### トレイト（Trait）
- **要約**：Rust / Rattle における「型が実装すべきメソッドの仕様」です（他言語の `interface` に近い仕組み）。
- **Rattle での役割**：`impl Model for T` のように構造体の数学モデルを定義したり、トレイト自体に `ghost` メンバーや契約を持たせたりできます。
- **参照**：[`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L238-L246)

---

## は行

### パニック（Panic）
- **要約**：実行時に回復不能なエラーが発生し、異常終了することです（Rust 由来の用語。他言語の未捕捉例外やアボートに相当）。
- **Rattle での扱い**：Plain Rattle では演算子や配列アクセスでパニックを起こさず、代わりにコンパイル時に安全性を証明させます。`#[total]` や `#[never_panics]` を付けた関数はパニックしないことが静的に証明されます。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L234)

### 不変条件（Invariant）
- **要約**：状態遷移の前後や任意の時点で、常に成り立ち続ける条件のことです。
- **Rattle での 2 種類**：
  - **型不変条件（Type Invariant）**：構造体（Struct）の `ghost` フィールドとして宣言し、その型のすべての値が常に満たすべき制約（例：`count ≤ max`）。
  - **ループ不変条件（Loop Invariant）**：`for` / `while` ループの各反復の開始・終了時に常に成り立つ性質（`proofs/Invariants.antt` に記述）。
- **参照**：[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md#L110) / [`rattle/docs/REFERENCE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#L330)

---

## 🎓 発展（Step 6・Step 7 で登場する用語）

### キュービカル型理論（Cartesian Cubical Type Theory）
- **要約**：AnTT の基盤となっている現代的な依存型理論で、等価性（`≡`）を「2 点をつなぐパス（道）」として扱うのが特徴です。
- **Rattle でのメリット**：従来の型理論では公理（Axiom）として追加するしかなかった関数外延性（Function Extensionality：全入力で同じ値を返す 2 関数は等しい）などを、計算的に 1 行で証明できます。
- **参照**：[`antt/README.md`](https://github.com/anthropics/rattle/blob/main/antt/README.md#L7) / [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L53)

### パス（Path / `≡`）
- **要約**：キュービカル型理論における等価性（`x ≡ y`）の表現です。
- **定義**：区間 `𝕀`（`0` から `1`）を受け取り、`0` で `x`、`1` で `y` を返す関数 `λ i. ...` として構成されます。
- **参照**：[`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L53) / [`antt/docs/primer.md#L945`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md#L945)

### ブートストラップ（Bootstrapping） / セルフホスティング（Self-hosting）
- **要約**：コンパイラを自分自身の言語で実装し（セルフホスティング）、既存の小さな処理系から段階的に自分自身をビルドし直すプロセス（ブートストラップ）です。
- **Rattle での流れ**：`bootstrap.sh` は ① Cargo で AnTT をビルド → ② AnTT 上の初期コンパイラで最初の Rattle コンパイラをビルド → ③ Rattle コンパイラ自身で再ビルドを繰り返し、最後の 2 つの O3 バイナリがバイト単位で一致することを検証します。
- **参照**：[`rattle/README.md`](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L13-L23)

### MIR（Mid-level Intermediate Representation / 中間表現）
- **要約**：Rattle コンパイラ内部で使われる中間表現（Rust の MIR に近い設計）です。
- **Rattle での役割**：ソース構文ではなく MIR 上に形式的な意味論（Semantics）が定義されており、契約はこの MIR 上の証明義務に変換されます。さらに検証済みバックエンドによって `x86-model` 上の機械語（Machine Code）バイナリまで意味保存が証明されます。
- **参照**：[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L38)

### `x86-model`（x86 形式モデル / Formal Model）
- **要約**：x86-64 CPU 命令と Linux プロセス（Process）の振る舞いを数式で厳密に定義した形式モデルです。
- **Rattle での役割**：「ソースは正しかったのにコンパイラ最適化のバグで壊れた機械語が出力された」という問題を防ぐため、最終的な実行ファイルのバイト列まで検証をつなげます。
- **参照**：[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L22) / [`x86-model/README.md`](https://github.com/anthropics/rattle/blob/main/x86-model/README.md)

---

## 🔣 よく出る記号・キーワード早見表

| 記号・キーワード | 意味 | 記述する場所 |
| :--- | :--- | :--- |
| `#![dialect(Rust)]` | 契約なしで通常の Rust と同様に書く方言モード（Rust Dialect）。`.rs` ファイルも同様 | `src/*.rt` の先頭（任意） |
| `#[total]` | 非パニックかつ停止性（Totality）を保証する宣言（ブロッキングしうる I/O 不可） | 関数定義の上 |
| `#[never_panics]` | 絶対にパニック（Panic）しないことの宣言（無限ループは許容） | 関数定義の上 |
| `#[unconfined]` | `println!` などの I/O やプロセス終了を許可する宣言 | `main` 関数など |
| `#[derive(Drop)]` | スコープ（Scope）終了時の自動破棄を許可する宣言（Rattle デフォルトの線形型 / Linear Type をアフィン型へ緩める） | `struct` / `enum` の上 |
| `requires { ... }` | 呼び出し側が証明すべき事前条件（Precondition） | 関数シグネチャ |
| `ensures { ... }` | 関数側が保証する事後条件（Postcondition） | 関数シグネチャ |
| `prove! { ... };` | 複数の証明義務で再利用する中間事実の宣言（実行されない） | 関数本体 |
| `result` | 関数の戻り値を指す予約名 | `ensures` 節 |
| `≡` | 数学的な等価性（AnTT のパス型 / Path Type） | 契約・`.antt` ファイル |
| `×` / `⊎` / `→` | 論理積（AND） / 論理和（OR） / 含意（IMPLIES） | 契約・`.antt` ファイル |
| `ℕ` / `ℤ` | 自然数（Natural Number：`u8` 等） / 符号付き整数（Integer：`i32` 等） | 契約・`.antt` ファイル |
| `abbrev` | 証明時に定義を展開して計算可能にする宣言（Abbreviation） | `specs/*.antt` など |
| `.now` | 不変参照（Immutable Reference, `&T`）が指す現在の値（例：`bytes.now`） | 契約・不変条件 |
| `λ now. ...` | ループ不変条件で現在のローカル変数スナップショットを受け取る引数（例：`now.bytes.now`） | `proofs/Invariants.antt` |
| `.old` / `.new` | 可変参照（Mutable Reference, `&mut T`）の変更前の値 / 借用終了時の値 | `&mut` 引数を持つ関数の `ensures` |
| `λ i. ...` | ラムダ式（Lambda Expression：無名関数やパス項の記述） | `.antt` ファイル |
| `impl Model for T` | 構造体 `T` を契約内でどの数学的値（Model：例 `ℕ` や `List`）として表現するかを定義 | `src/*.rt` |
