# 【非公式】Rattle 入門ガイド（プログラミング経験者向け・図解＆ステップ演習つき）

> **⚠️ これは非公式の個人学習用リポジトリです（Unofficial Personal Study Repository）**
> 本リポジトリは Anthropic PBC とは一切関係のない個人の学習用教材であり、Anthropic の公式プロジェクト・公認ドキュメントではありません。
> 公式のソースコード本体（[`anthropics/rattle`](https://github.com/anthropics/rattle)）はこのリポジトリには含まれておらず（`vendor/` を `.gitignore` で除外）、必要に応じて各自で別途 clone して参照する構成になっています。

> [!NOTE]
> **Rattle とは？**（参照：[`anthropics/rattle` `README.md`](https://github.com/anthropics/rattle/blob/main/README.md)）
> Anthropic が 2026 年 12 月にオープンソース公開した、Rust に似た構文のプログラミング言語です。
> 通常の言語ではテスト（単体テストなど）で代表ケースを検証しますが、Rattle では **関数の「事前条件（`requires`）」と「事後条件（`ensures`）」をコードに書き、付属の証明チェッカー AnTT がすべての入力について契約が満たされることをコンパイル時に数学的に検証します。** 契約の証明が通らないコードはビルドエラーになります。
>
> **対象読者**：Python / TypeScript / Java / Go / C など何らかのプログラミング経験があり、**形式検証（Formal Verification）や Rattle / AnTT は初めての方**（Rust 未経験でも読めるように、所有権・借用などの概念は必要な箇所で補足します）。

> [!TIP]
> **📱 スマホ・ブラウザ版（PC・環境構築不要）**：
> 👉 **[https://t-keisuke-0.github.io/study_rattle/](https://t-keisuke-0.github.io/study_rattle/)**
> Step 0〜7 の解説、図解 15 枚のタップ拡大、リアルタイム検索できる用語集、8 問クイズ、さらに **Unicode 記号（`≡` `≤` `×` `ℕ` `λ` 等）の 1 タップ入力バー付き穴埋め演習チェッカー（全 30 項目・自動保存）** がスマホのブラウザだけで完結します。

### 🔰 最初に押さえる 6 つのキーワード

形式検証に特有の基本用語です（カッコ内は公式ドキュメントの英語原語）。

| 用語（英語の原語） | 意味 | エンジニア向けのイメージ |
| :--- | :--- | :--- |
| **形式検証**（Formal Verification） | プログラムが仕様を満たすことを、数学的証明で静的に検証すること | 抜き打ちのテストケースではなく、型チェックのように全入力を網羅検証 |
| **契約**（Contract） | 関数インターフェースに付ける「事前条件」と「事後条件」の組 | 実行時 `assert` をコンパイル時証明に引き上げたもの |
| **`requires`**（事前条件 / Precondition） | 関数を**呼び出す側**が満たすべき前提条件 | 関数の入口チェック（ただし実行時ではなくコンパイル時に証明） |
| **`ensures`**（事後条件 / Postcondition） | 関数が**終了時**に必ず成り立つことを保証する結果条件 | 戻り値や状態変更に対する静的な保証 |
| **証明**（Proof） | `requires` から `ensures` や安全性が必ず導かれることの論理的根拠 | 型チェックを通すための根拠データ（簡単なものは自動生成） |
| **AnTT**（証明支援系 / Proof Assistant） | 仕様と証明の記述・機械検証を担う、Rattle 付属の証明チェッカー | 証明に 1 行の飛躍もないか検証する厳格な型チェッカー |

その他の用語は各 Step で登場したタイミングで解説します。[用語集（docs/glossary.md）](./docs/glossary.md) も随時参照してください。

---

## 📊 まずは図で全体像をつかもう

### 図 1：なぜ Rattle が生まれたのか？（テスト vs 形式検証）

![従来のテストとRattleの形式検証の違い](./assets/01-why-rattle.svg)

### 図 2：Rattle のパイプライン（ソースコードから検証済みバイナリまで）

![Rattleのパイプライン：ソースコードから検証済みバイナリまで](./assets/02-architecture.svg)

### 図 3：Rattle の契約付き関数の読み方

![Rattle関数の契約の読み方](./assets/03-contract-anatomy.svg)

---

## 🗺️ 学習ロードマップ（Step 0 〜 Step 7）

![学習ロードマップ（Step 0 〜 Step 7）](./assets/00-roadmap.svg)

> 「出てくるキーワード」は、その Step で **初めて解説する Rattle / 形式検証固有の概念** です。

| Step | テーマ | 出てくるキーワード | 目安時間 | 解説 | サンプル | 演習・解答 |
| :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| **Step 0** | Rattle とは？ テストと形式検証の違い | 形式検証（Formal Verification） | 10 分 | [step00-overview.md](./steps/step00-overview.md) | — | 解説内の確認クイズ |
| **Step 1** | コード・仕様・証明を 3 フォルダに分ける理由 | `src/`・`specs/`・`proofs/`・方言（Dialect） | 15 分 | [step01-project-structure.md](./steps/step01-project-structure.md) | [examples/step02_max/](./examples/step02_max/) | 解説内の設計ワーク |
| **Step 2** | 契約プログラミングの基本 | `#[total]`・`requires`・`ensures`・証明義務 | 20 分 | [step02-contracts.md](./steps/step02-contracts.md) | [examples/step02_max/](./examples/step02_max/) | [演習](./exercises/step02_contracts/) / [解答](./solutions/step02_contracts/) |
| **Step 3** | 配列の境界チェックをゼロコスト化する | `.now`・`Vec::at`・検証付き `unsafe` | 20 分 | [step03-memory-safety.md](./steps/step03-memory-safety.md) | [examples/step03_safe_vec/](./examples/step03_safe_vec/) | [演習](./exercises/step03_safe_slice/) / [解答](./solutions/step03_safe_slice/) |
| **Step 4** | 状態変更（`&mut`）の契約と型の不変条件 | `.old`/`.new`・`ghost`・型不変条件・線形型 | 25 分 | [step04-mutable-state.md](./steps/step04-mutable-state.md) | [examples/step04_even_and_stack/](./examples/step04_even_and_stack/) | [演習](./exercises/step04_invariants/) / [解答](./solutions/step04_invariants/) |
| **Step 5** | ループの証明（不変条件と停止性の尺度） | ループ不変条件（Loop Invariant）・停止性の尺度 | 25 分 | [step05-loops-and-invariants.md](./steps/step05-loops-and-invariants.md) | [examples/step05_count_above/](./examples/step05_count_above/) | [演習](./exercises/step05_loop_invariant/) / [解答](./solutions/step05_loop_invariant/) |
| **Step 6** | 証明チェッカー AnTT 入門 | 依存型（Dependent Types）・パス型 `≡` | 25 分 | [step06-antt-basics.md](./steps/step06-antt-basics.md) | [examples/step06_antt_paths/](./examples/step06_antt_paths/) | [演習](./exercises/step06_antt_paths/) / [解答](./solutions/step06_antt_paths/) |
| **Step 7** | MIR → `x86-model` の検証・実機ビルド・AI 連携 | MIR・`x86-model`・信頼ベース（TCB） | 20 分 | [step07-x86-and-workflow.md](./steps/step07-x86-and-workflow.md) | — | 総合仕様レビュー演習 |

📖 **わからない言葉が出てきたら：** [用語集（docs/glossary.md）](./docs/glossary.md) をいつでも参照してください。

---

## 🚀 おすすめの進め方（スマホ・Windows・macOS・Linux どれでも今すぐ学習OK！）

> [!IMPORTANT]
> 公式の Rattle コンパイラは現在 **x86-64 Linux（AVX2 対応 CPU）** のみサポートしており、ソースからの初回ブートストラップには高いマシン性能（目安：12 コア・32 GiB RAM・4〜6 時間）が必要です（参照：[`rattle/README.md` — Getting started / Building from source](https://github.com/anthropics/rattle/blob/main/rattle/README.md#L29-L65)）。そのため Windows や macOS（特に Apple Silicon）ではネイティブビルドできません。
> この教材は **環境構築なしで、スマホのブラウザ（[GitHub Pages 版](https://t-keisuke-0.github.io/study_rattle/)）や Windows / macOS / Linux のどれでも Rattle と AnTT の文法・契約設計・証明の仕組みを学べる** ように構成しています。実機や VM でのビルド手順は [Step 7](./steps/step07-x86-and-workflow.md) で解説します。

### スマホ・ブラウザだけで学ぶ場合（一番手軽）

1. **[スマホ・ブラウザ版（GitHub Pages）](https://t-keisuke-0.github.io/study_rattle/)** を開く（iOS Safari / Android Chrome で「ホーム画面に追加」するとアプリのように使えます）
2. 下部ナビから **レッスン（Step 0〜7）→ 演習（1 タップ記号入力＋その場で自動採点）→ クイズ** の順に進める（進捗と入力コードはブラウザの `localStorage` に自動保存）

### PC（ローカル）でファイルを編集しながら学ぶ場合

1. **`steps/stepXX-*.md` を読む**（図解と具体例で概念をつかむ）
2. **`examples/` の完成コードを見て、`exercises/` の `TODO` を自分で埋める**（手を動かして契約や仕様を書く）
3. **セルフチェック＆解答比較をする**
   - 付属の簡易チェックスクリプト（Python 3 標準ライブラリのみ・追加インストール不要・macOS 標準 `python3` 対応）で演習の進捗と理解度クイズをチェックできます：
   ```sh
   # macOS / Linux の場合（Windows PowerShell は `python3` を `python` に読み替えて実行）
   python3 scripts/check_exercises.py

   # Step 0〜7 の理解度ミニクイズに挑戦
   python3 scripts/check_exercises.py --quiz
   ```
   - 終わったら `solutions/` の解答例＆解説と見比べて理解を深めましょう！

> ※ `scripts/check_exercises.py` は学習用の簡易セルフチェックツールです（本物の AnTT 数学証明カーネルではありません）。本物のビルド＆証明チェック手順は [Step 7](./steps/step07-x86-and-workflow.md) をご覧ください。

---

## 📁 リポジトリ構成

```text
study_rattle/
├── README.md                  # ← いま見ているファイル（図解＆ロードマップ）
├── index.html                 # スマホ・ブラウザ学習アプリ本体（GitHub Pages エントリ）
├── .nojekyll                  # GitHub Pages 静的配信用設定
├── .gitattributes             # テキストファイルの改行コード（LF）固定設定
├── LICENSE                    # Apache License 2.0
├── NOTICE                     # 著作権・帰属表示（Anthropic PBC ほか）
├── .gitignore                 # vendor/（別途 clone する公式リポジトリ）やキャッシュを除外
├── sitemap.xml                # 検索エンジン向けサイトマップ（build_site.py で自動生成）
├── robots.txt                 # クローラ向け設定（build_site.py で自動生成）
├── lessons/                   # SEO・直接閲覧用の Step 別静的 HTML ページ（自動生成）
│   ├── step00.html〜step07.html
│   └── glossary.html
├── site/                      # スマホ・ブラウザ学習アプリ用アセット（JS / CSS / 生成データ）
│   ├── app.js                 #   画面遷移・進捗保存・記号バー・図解ズーム
│   ├── checker.js             #   ブラウザ完結の演習セルフチェック＆クイズ
│   ├── data.js                #   build_site.py で自動生成する教材データ
│   └── style.css              #   モバイル対応 Light / Dark スタイル
├── assets/                    # README・各 Step 用の図解 SVG・OGP 画像・favicon
│   ├── 00-roadmap.svg         #   学習ロードマップ（Step 0 〜 Step 7）
│   ├── 01-why-rattle.svg      #   テスト vs 形式検証
│   ├── 02-architecture.svg    #   Rattle の検証パイプライン
│   ├── 03-contract-anatomy.svg#   契約付き関数の読み方
│   ├── step00〜step07-*.svg   #   各 Step 解説内の図解
│   ├── og-image.png           #   SNS / Slack シェア用 OGP 画像
│   └── favicon.svg            #   ブラウザタブ用 SVG アイコン
├── docs/
│   └── glossary.md            # Rattle / AnTT 用語集（英語原語つき）
├── steps/                     # Step 0 〜 Step 7 の段階的テキスト
│   ├── step00-overview.md
│   ├── step01-project-structure.md
│   ├── step02-contracts.md
│   ├── step03-memory-safety.md
│   ├── step04-mutable-state.md
│   ├── step05-loops-and-invariants.md
│   ├── step06-antt-basics.md
│   └── step07-x86-and-workflow.md
├── examples/                  # 読んで学ぶ完成サンプル（公式構成に準拠）
│   ├── step02_max/
│   ├── step03_safe_vec/
│   ├── step04_even_and_stack/
│   ├── step05_count_above/
│   └── step06_antt_paths/
├── exercises/                 # 手を動かして穴埋めする演習ファイル
│   ├── step02_contracts/
│   ├── step03_safe_slice/
│   ├── step04_invariants/
│   ├── step05_loop_invariant/
│   └── step06_antt_paths/
├── solutions/                 # 各演習の解答例と解説
│   ├── step02_contracts/
│   ├── step03_safe_slice/
│   ├── step04_invariants/
│   ├── step05_loop_invariant/
│   └── step06_antt_paths/
├── scripts/
│   ├── check_exercises.py     # 演習の進捗チェック＆理解度クイズ CLI
│   └── build_site.py          # Markdown・演習から site/data.js・lessons/*.html・SEO ファイルを生成
└── vendor/                    # （.gitignore 対象：必要に応じて公式リポジトリを別途 clone）
    └── rattle/
```

---

## 📦 公式 `anthropics/rattle` を手元に clone して一緒に参照する（任意・上級者向け）

> 学習を進めるだけならこの手順は不要です。公式のソースコードを直接読みたくなったときに使ってください。

本リポジトリは `vendor/` を `.gitignore` で除外しているため、公式ソース本体は同梱していません。
手元で一次資料（[`rattle/docs/GUIDE.md`](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md) や [`antt/docs/primer.md`](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md)）やデモコードを直接開きたい場合は、以下のコマンドで `vendor/rattle/` に clone できます。

### Linux / macOS / WSL2 の場合（通常）

```bash
git clone --depth 1 https://github.com/anthropics/rattle.git vendor/rattle
```

### Windows（PowerShell）の場合

> ※ 以下は、公式リポジトリを Windows（NTFS）で閲覧用に取得するための本教材独自の補足手順です（公式ドキュメントは Linux 環境のみ記載）。

<details>
<summary>Windows 用の手順を開く（ファイル名の制限があるため少し手順が増えます）</summary>

> ⚠️ Windows（NTFS）では予約ファイル名（`con.rs`, `Con.antt`）および `*` を含むファイル（`pushout_iso*.antt`）の計 4 ファイルがチェックアウトできないため、`sparse-checkout` で該当 4 ファイルのみ除外して展開します。
> また上流リポジトリには約 1,281 件のシンボリックリンクが含まれるため、Windows の既定設定では一部ファイル（例：`Path.antt` 等）がリンク先パス 1 行だけのテキストとして展開されます。その場合は表示されたリンク先（`third_party/...`）を開くか、Windows の「開発者モード」を有効化した上で `-c core.symlinks=true` を付けて clone してください（※実際にビルド・実行する場合は [Step 7](./steps/step07-x86-and-workflow.md) の通り WSL2 / Linux 内で clone してください）。

```powershell
git clone --depth 1 --no-checkout https://github.com/anthropics/rattle.git vendor/rattle
git -C vendor/rattle sparse-checkout set --no-cone "/*" `
  "!/antt/crates/antt-refiner/src/con.rs" `
  "!/antt/mathlib/third_party/mathlib/src/Names/Con.antt" `
  "!/antt/port/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt" `
  "!/antt/third_party/cubical/overrides/Cubical.Hits.Pushout.Properties/pushout_iso*.antt"
git -C vendor/rattle config core.protectNTFS false
git -C vendor/rattle checkout -f HEAD
```

</details>

---

## ⚠️ 学習前の大切な注意点・ライセンス・免責

- **公式 Rattle の位置づけ**：[`anthropics/rattle`](https://github.com/anthropics/rattle) は Anthropic による **研究プレビュー（Research Preview＝研究段階のお試し版）** であり、セキュリティ監査未実施・本番利用非推奨・外部コントリビューション非受付と明記されています。
  - 原文（[`README.md`](https://github.com/anthropics/rattle/blob/main/README.md#L3-L6)）：*"Research preview. Not maintained and not accepting contributions."* / *"Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code."*
- **非公式の学習教材**：本リポジトリは個人の学習目的で作成した非公式ガイドであり、Anthropic PBC による公認・保証はありません。また「Rattle」「Anthropic」等の名称・商標は各権利者に帰属します。
- **ライセンスと帰属**：本リポジトリは [Apache License 2.0](./LICENSE) のもとで公開しています。`examples/` 等に含まれる公式ドキュメント由来のサンプルコード（`Copyright 2026 Anthropic PBC`, Apache-2.0）の帰属・改変表示は [NOTICE](./NOTICE) および各ファイル冒頭に記載しています。

---

👉 さあ、まずは **[Step 0：Rattle とは？ テストと形式検証の違い](./steps/step00-overview.md)** から始めましょう！
