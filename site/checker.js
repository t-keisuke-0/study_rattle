// Client-side port of scripts/check_exercises.py (all 30 exercise checks + 8 quiz questions).
// Unofficial study self-checker for mobile/browser use (not the real AnTT proof kernel).

(function (global) {
  "use strict";

  function stripComments(text, ext) {
    if (ext === ".rt") {
      return text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/.*/g, "");
    }
    return text.replace(/\{-[\s\S]*?-\}/g, "").replace(/--.*/g, "");
  }

  function escapeRegex(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function extractFnHeader(code, fnName) {
    const re = new RegExp(`(?:#\\[[^\\]]*\\]\\s*)*(?:pub\\s+)?fn\\s+${escapeRegex(fnName)}\\b`);
    const m = re.exec(code);
    if (!m) return "";
    const start = m.index;
    let pos = m.index + m[0].length;
    const n = code.length;
    let paren = 0;
    while (pos < n) {
      const ch = code[pos];
      if (ch === "(") paren++;
      else if (ch === ")") {
        paren--;
        if (paren === 0) {
          pos++;
          break;
        }
      }
      pos++;
    }
    while (pos < n) {
      const braceIdx = code.indexOf("{", pos);
      if (braceIdx === -1) return code.slice(start);
      const between = code.slice(pos, braceIdx);
      if (/\b(?:requires|ensures|total_if|panics_only_if|canceled|spec)\b/.test(between)) {
        let depth = 1;
        let p = braceIdx + 1;
        while (p < n && depth > 0) {
          if (code[p] === "{") depth++;
          else if (code[p] === "}") depth--;
          p++;
        }
        pos = p;
        continue;
      }
      return code.slice(start, braceIdx);
    }
    return code.slice(start);
  }

  function extractFnBody(code, fnName) {
    const header = extractFnHeader(code, fnName);
    if (!header) return "";
    const idx = code.indexOf(header);
    const braceStart = code.indexOf("{", idx + header.length);
    if (braceStart === -1) return "";
    let depth = 1;
    let p = braceStart + 1;
    const n = code.length;
    while (p < n && depth > 0) {
      if (code[p] === "{") depth++;
      else if (code[p] === "}") depth--;
      p++;
    }
    return code.slice(braceStart, p);
  }

  function extractProveBlocks(body) {
    const blocks = [];
    const re = /\bprove!\s*\{/g;
    let m;
    while ((m = re.exec(body)) !== null) {
      let p = m.index + m[0].length;
      let depth = 1;
      while (p < body.length && depth > 0) {
        if (body[p] === "{") depth++;
        else if (body[p] === "}") depth--;
        p++;
      }
      blocks.push(body.slice(m.index + m[0].length, p - 1));
    }
    return blocks.join("\n");
  }

  function extractStructBlock(code, structName) {
    const re = new RegExp(`(?:#\\[[^\\]]*\\]\\s*)*(?:pub\\s+)?struct\\s+${escapeRegex(structName)}\\b`);
    const m = re.exec(code);
    if (!m) return "";
    const braceStart = code.indexOf("{", m.index + m[0].length);
    if (braceStart === -1) return "";
    let depth = 1;
    let p = braceStart + 1;
    while (p < code.length && depth > 0) {
      if (code[p] === "{") depth++;
      else if (code[p] === "}") depth--;
      p++;
    }
    return code.slice(m.index, p);
  }

  function extractRecordField(code, fieldName) {
    const re = new RegExp(`\\b${escapeRegex(fieldName)}\\s*=\\s*([^;\\}]+)`);
    const m = re.exec(code);
    return m ? m[1].trim() : "";
  }

  function extractClauses(header, kind) {
    const results = [];
    const re = new RegExp(`\\b${escapeRegex(kind)}\\b[^\\{]*\\{`, "g");
    let m;
    while ((m = re.exec(header)) !== null) {
      let p = m.index + m[0].length;
      let depth = 1;
      while (p < header.length && depth > 0) {
        if (header[p] === "{") depth++;
        else if (header[p] === "}") depth--;
        p++;
      }
      results.push(header.slice(m.index + m[0].length, p - 1));
    }
    return results;
  }

  function checkAnttSyntaxPitfalls(text) {
    if (/<=|>=/.test(text)) {
      return "⚠️ AnTT/Rattle の契約句では ASCII の `<=` / `>=` ではなく Unicode の `≤` を使ってください。";
    }
    if (/&&|\|\|/.test(text)) {
      return "⚠️ AnTT/Rattle の契約句では論理積・論理和に `&&` / `||` ではなく `×`（かつ）/ `⊎`（または）を使ってください。";
    }
    if (/(?:[^\s(][≤≥≡×⊎]|[≤≥≡×⊎][^\s)])/.test(text)) {
      return "⚠️ AnTT では演算子（`≤`・`≡`・`×` 等）の前後に必ず半角スペースを入れてください（例: `b ≤ a`）。";
    }
    return null;
  }

  function checkClause(fnName, kind, patterns, hint) {
    return function (code) {
      const header = extractFnHeader(code, fnName);
      const clauses = extractClauses(header, kind);
      if (!clauses.length) return { ok: false, hint };
      const joined = clauses.join("\n");
      const pitfall = checkAnttSyntaxPitfalls(joined);
      if (pitfall) return { ok: false, hint: pitfall };
      for (const pat of patterns) {
        if (!pat.test(joined)) return { ok: false, hint };
      }
      return { ok: true, hint: "" };
    };
  }

  function checkRegex(pat, hint, opts) {
    const scope = opts && opts.scope;
    const pitfalls = opts && opts.checkPitfalls;
    return function (code) {
      const target = scope ? scope(code) : code;
      if (pitfalls) {
        const pitfall = checkAnttSyntaxPitfalls(target);
        if (pitfall) return { ok: false, hint: pitfall };
      }
      if (pat.test(target)) return { ok: true, hint: "" };
      return { ok: false, hint };
    };
  }

  function checkAllPatterns(patterns, hint, scope) {
    return function (code) {
      const target = scope(code);
      if (!target) return { ok: false, hint };
      const pitfall = checkAnttSyntaxPitfalls(target);
      if (pitfall) return { ok: false, hint: pitfall };
      for (const pat of patterns) {
        if (!pat.test(target)) return { ok: false, hint };
      }
      return { ok: true, hint: "" };
    };
  }

  function combine(fn1, fn2) {
    return function (code) {
      const r1 = fn1(code);
      const r2 = fn2(code);
      return { ok: r1.ok && r2.ok, hint: r1.ok ? r2.hint : r1.hint };
    };
  }

  const SPECS = {
    "step02_contracts/src/lib.rt": [
      {
        label: "safe_sub の requires（アンダーフロー防止）",
        fn: checkClause("safe_sub", "requires", [/(?:\bb\s+≤\s+a\b|\ba\s+≥\s+b\b)/m], "safe_sub に `requires { b ≤ a }` を追加しましょう。"),
      },
      {
        label: "safe_sub の ensures",
        fn: checkClause("safe_sub", "ensures", [/(?:\bresult\s+≡\s+a\s+-\s+b\b|\ba\s+-\s+b\s+≡\s+result\b)/m], "safe_sub に `ensures { result ≡ a - b }` を追加しましょう。"),
      },
      {
        label: "midpoint の prove! 宣言",
        fn: checkRegex(/(?:left\s+\+\s+right|right\s+\+\s+left)\s+<\s+256/m, "midpoint の本体に `prove! { left + right < 256 };` を書きましょう。", {
          scope: (c) => extractProveBlocks(extractFnBody(c, "midpoint")),
          checkPitfalls: true,
        }),
      },
      {
        label: "clamp の requires（lo ≤ hi）",
        fn: checkClause("clamp", "requires", [/(?:\blo\s+≤\s+hi\b|\bhi\s+≥\s+lo\b)/m], "clamp に `requires { lo ≤ hi }` を追加しましょう。"),
      },
      {
        label: "clamp の ensures（specs.clamped 参照）",
        fn: checkClause("clamp", "ensures", [/(?:\bresult\s+≡\s+specs\.clamped\s+x\s+lo\s+hi\b|\bspecs\.clamped\s+x\s+lo\s+hi\s+≡\s+result\b)/m], "clamp に `ensures { result ≡ specs.clamped x lo hi }` を追加しましょう。"),
      },
    ],
    "step02_contracts/specs/Lib.antt": [
      {
        label: "clamped の型シグネチャ（abbrev pub）",
        fn: checkRegex(/^\s*abbrev\s+pub\s+clamped\s*:\s*ℕ\s+→\s+ℕ\s+→\s+ℕ\s+→\s+ℕ/m, "`abbrev pub clamped : ℕ → ℕ → ℕ → ℕ` をコメントアウト解除して定義しましょう。"),
      },
      {
        label: "clamped の定義本体（cond と ltb）",
        fn: checkRegex(/^\s*clamped\s+\w+\s+\w+\s+\w+\s*=.*cond.*ltb/m, "`clamped x lo hi = cond (ltb x lo) lo (cond (ltb hi x) hi x)` のように書きましょう。"),
      },
    ],
    "step03_safe_slice/src/lib.rt": [
      {
        label: "first の requires（空でないスライス）",
        fn: checkClause("first", "requires", [/(?:\b0\s+<\s+length\s+xs\.now\b|\blength\s+xs\.now\s+>\s+0\b|\b1\s+≤\s+length\s+xs\.now\b)/m], "first に `requires { 0 < length xs.now }` を書きましょう。"),
      },
      {
        label: "first の ensures（specs.IsAt）",
        fn: checkClause("first", "ensures", [/\bspecs\.IsAt\s+xs\.now\s+0\s+result\b/m], "first に `ensures { specs.IsAt xs.now 0 result }` を書きましょう。"),
      },
      {
        label: "last の requires",
        fn: checkClause("last", "requires", [/(?:\b0\s+<\s+length\s+xs\.now\b|\blength\s+xs\.now\s+>\s+0\b|\b1\s+≤\s+length\s+xs\.now\b)/m], "last に `requires { 0 < length xs.now }` を書きましょう。"),
      },
      {
        label: "last の ensures",
        fn: checkClause("last", "ensures", [/\bspecs\.IsAt\s+xs\.now\s+\(length\s+xs\.now\s+-\s+1\)\s+result\b/m], "last に `ensures { specs.IsAt xs.now (length xs.now - 1) result }` を書きましょう。"),
      },
      {
        label: "subslice の requires（(start ≤ end) × (end ≤ length xs.now)）",
        fn: checkClause("subslice", "requires", [/\bstart\s+≤\s+end\b/m, /\s×\s/m, /\bend\s+≤\s+length\s+xs\.now\b/m], "subslice に `requires { (start ≤ end) × (end ≤ length xs.now) }` を書きましょう。"),
      },
      {
        label: "subslice の ensures（result.now の長さ）",
        fn: checkClause("subslice", "ensures", [/(?:\blength\s+result\.now\s+≡\s+end\s+-\s+start\b|\bend\s+-\s+start\s+≡\s+length\s+result\.now\b)/m], "subslice に `ensures { length result.now ≡ end - start }` を書きましょう。"),
      },
    ],
    "step04_invariants/src/lib.rt": [
      {
        label: "BoundedCounter に #[derive(Drop)] を付与",
        fn: checkRegex(/#\[derive\([^)]*Drop[^)]*\)\][\s\S]*?struct\s+BoundedCounter/m, "Rattle の型はデフォルトで線形型なので `#[derive(Drop)]` を付けましょう。", {
          scope: (c) => extractStructBlock(c, "BoundedCounter"),
        }),
      },
      {
        label: "BoundedCounter の ghost 型不変条件（count ≤ max）",
        fn: checkRegex(/ghost\s+within\s*:\s*\{[^}]*\bcount\s+≤\s+max\b[^}]*\}/m, "構造体内に `ghost within: { count ≤ max },` を追加しましょう。", {
          scope: (c) => extractStructBlock(c, "BoundedCounter"),
          checkPitfalls: true,
        }),
      },
      {
        label: "BoundedCounter::increment の requires と ensures（count + 1 × max 不変）",
        fn: combine(
          checkClause("increment", "requires", [/(?:\bself\.old\.count\s+<\s+self\.old\.max\b|\bself\.old\.max\s+>\s+self\.old\.count\b)/m], "increment に `requires { self.old.count < self.old.max }` を書きましょう。"),
          checkClause("increment", "ensures", [
            /(?:\bself\.new\.count\s+≡\s+self\.old\.count\s+\+\s+1\b|\bself\.old\.count\s+\+\s+1\s+≡\s+self\.new\.count\b)/m,
            /\s×\s/m,
            /(?:\bself\.new\.max\s+≡\s+self\.old\.max\b|\bself\.old\.max\s+≡\s+self\.new\.max\b)/m,
          ], "increment に `ensures { (self.new.count ≡ self.old.count + 1) × (self.new.max ≡ self.old.max) }` を書きましょう。")
        ),
      },
      {
        label: "Wallet::deposit の requires（u64 上界）と ensures（.old / .new）",
        fn: combine(
          checkClause("deposit", "requires", [
            /(?:self\.old\s+\+\s+amount|amount\s+\+\s+self\.old)\s+(?:<\s+(?:2\s+\^\s+64|18446744073709551616)\b|≤\s+(?:2\s+\^\s+64\s+-\s+1|18446744073709551615)\b)/m,
          ], "deposit に `requires { self.old + amount < 2 ^ 64 }`（または `≤ 18446744073709551615`）を書きましょう。"),
          checkClause("deposit", "ensures", [
            /(?:\bself\.new\s+≡\s+(?:self\.old\s+\+\s+amount|amount\s+\+\s+self\.old)\b|\b(?:self\.old\s+\+\s+amount|amount\s+\+\s+self\.old)\s+≡\s+self\.new\b)/m,
          ], "deposit に `ensures { self.new ≡ self.old + amount }` を書きましょう。")
        ),
      },
      {
        label: "Wallet::withdraw の requires と ensures（.old / .new）",
        fn: combine(
          checkClause("withdraw", "requires", [/(?:\bamount\s+≤\s+self\.old\b|\bself\.old\s+≥\s+amount\b)/m], "withdraw に `requires { amount ≤ self.old }` を書きましょう。"),
          checkClause("withdraw", "ensures", [/(?:\bself\.new\s+≡\s+self\.old\s+-\s+amount\b|\bself\.old\s+-\s+amount\s+≡\s+self\.new\b)/m], "withdraw に `ensures { self.new ≡ self.old - amount }` を書きましょう。")
        ),
      },
    ],
    "step05_loop_invariant/specs/Lib.antt": [
      {
        label: "zeros の型シグネチャ（abbrev pub）",
        fn: checkRegex(/^\s*abbrev\s+pub\s+zeros\s*:\s*List\s+ℕ\s+→\s+ℕ/m, "`abbrev pub zeros : List ℕ → ℕ` を定義しましょう。"),
      },
      {
        label: "zeros の空リスト・再帰節",
        fn: checkRegex(/^\s*zeros\s*\[\]\s*=\s*(?:0|zero)\b[\s\S]*?^\s*zeros\s*\((\w+)\s+∷\s+(\w+)\)\s*=.*eqb.*zeros\s+\2/m, "`zeros [] = 0` と `zeros (x ∷ rest) = cond (eqb x 0) 1 0 + zeros rest` を書きましょう。"),
      },
    ],
    "step05_loop_invariant/src/lib.rt": [
      {
        label: "count_zeros の #[total] と ensures",
        fn: combine(
          checkRegex(/#\[total\]/m, "count_zeros に `#[total]` を付けましょう。", {
            scope: (c) => extractFnHeader(c, "count_zeros"),
          }),
          checkClause("count_zeros", "ensures", [/(?:\bresult\s+≡\s+specs\.zeros\s+bytes\.now\b|\bspecs\.zeros\s+bytes\.now\s+≡\s+result\b)/m], "count_zeros に `ensures { result ≡ specs.zeros bytes.now }` を付けましょう。")
        ),
      },
      {
        label: "count_zeros_while の ensures",
        fn: checkClause("count_zeros_while", "ensures", [/(?:\bresult\s+≡\s+specs\.zeros\s+bytes\.now\b|\bspecs\.zeros\s+bytes\.now\s+≡\s+result\b)/m], "count_zeros_while に `ensures { result ≡ specs.zeros bytes.now }` を付けましょう。"),
      },
    ],
    "step05_loop_invariant/proofs/Invariants.antt": [
      {
        label: "count_zeros の loop-x（結果保存 × オーバーフロー防止）",
        fn: checkAllPatterns([
          /^λ\s*now\./m,
          /(?:now\.count\s+\+\s+zeros\s+now\.x-iterator\s+≡\s+zeros\s+now\.bytes\.now|zeros\s+now\.bytes\.now\s+≡\s+now\.count\s+\+\s+zeros\s+now\.x-iterator)/m,
          /\s×\s/m,
          /(?:now\.count\s+\+\s+length\s+now\.x-iterator|length\s+now\.x-iterator\s+\+\s+now\.count)\s+≤\s+length\s+now\.bytes\.now/m,
        ], "loop-x に `now.count + zeros now.x-iterator ≡ zeros now.bytes.now` と `now.count + length now.x-iterator ≤ length now.bytes.now` を `×` でつないで書きましょう。", (c) => extractRecordField(c, "loop-x")),
      },
      {
        label: "count_zeros_while の loop-i 不変条件（結果保存 × オーバーフロー防止上界）",
        fn: checkAllPatterns([
          /^λ\s*now\./m,
          /(?:now\.count\s+\+\s+zeros\s+\(drop\s+now\.i\s+now\.bytes\.now\)\s+≡\s+zeros\s+now\.bytes\.now|zeros\s+now\.bytes\.now\s+≡\s+now\.count\s+\+\s+zeros\s+\(drop\s+now\.i\s+now\.bytes\.now\))/m,
          /\s×\s[\s\S]*\s×\s/m,
          /\bnow\.count\s+≤\s+now\.i\b/m,
          /\bnow\.i\s+≤\s+length\s+now\.bytes\.now\b/m,
        ], "loop-i に `now.count + zeros (drop now.i now.bytes.now) ≡ zeros now.bytes.now`、`now.count ≤ now.i`、`now.i ≤ length now.bytes.now` の 3 つを `×` でつないで書きましょう。", (c) => extractRecordField(c, "loop-i")),
      },
      {
        label: "count_zeros_while の停止性尺度 loop-i-measure",
        fn: checkRegex(/^λ\s*now\.\s*length\s+now\.bytes\s+-\s+now\.i\b/m, "`loop-i-measure = λ now. length now.bytes - now.i;` を書きましょう。", {
          scope: (c) => extractRecordField(c, "loop-i-measure"),
        }),
      },
    ],
    "step06_antt_paths/Paths.antt": [
      {
        label: "smaller の定義",
        fn: checkRegex(/^\s*smaller\s+x\s+y\s*=\s*cond\s*\((?:ltb\s+x\s+y\)\s+x\s+y|ltb\s+y\s+x\)\s+y\s+x)\b/m, "`smaller x y = cond (ltb x y) x y`（または `cond (ltb y x) y x`）と書きましょう。"),
      },
      {
        label: "my-refl（定数パス λ i. x）",
        fn: checkRegex(/^\s*my-refl\s*(?:\{x\s*=\s*x\}|\{x\})\s*=\s*λ\s*(?:\w+|_)\.\s*x\b/m, "`my-refl {x = x} = λ i. x`（または `λ _. x`）と書きましょう。"),
      },
      {
        label: "my-ap（λ i. f (p i)）",
        fn: checkRegex(/^\s*my-ap\s+f\s+p\s*=\s*λ\s*(\w+)\.\s*f\s*\(p\s+\1\)/m, "`my-ap f p = λ i. f (p i)` と書きましょう。"),
      },
      {
        label: "my-fun-ext（λ i x. h x i）",
        fn: checkRegex(/^\s*my-fun-ext\s+h\s*=\s*λ\s*(\w+)\s+(\w+)\.\s*h\s+\2\s+\1\b/m, "`my-fun-ext h = λ i x. h x i` と書きましょう。"),
      },
      {
        label: "pair-path（λ i. (p i, q i)）",
        fn: checkRegex(/^\s*pair-path\s+p\s+q\s*=\s*λ\s*(\w+)\.\s*\(p\s+\1,\s*q\s+\1\)/m, "`pair-path p q = λ i. (p i, q i)` と書きましょう。"),
      },
    ],
  };

  const QUIZ_QUESTIONS = [
    {
      step: "Step 0",
      q: "Rattle で検証済みビルドが通ったとき、人間が正しさを確認するために読む必要がある場所はどれ？",
      choices: [
        "proofs/ にある全証明スクリプトの 1 行 1 行",
        "関数の契約（requires/ensures）、specs/（仕様・import する lemmas/ 含む）、BUILD.bazel の公理・設定",
        "生成された x86-64 アセンブリのバイナリ全体",
      ],
      ans: 1,
      exp: "信頼ベースが正しく機能する前提で、実装本体と proofs/ は AnTT が機械的にチェックするため、人間は短い「仕様・契約（import する lemmas/ 含む）と BUILD.bazel」のレビューに集中できます。",
    },
    {
      step: "Step 1",
      q: "Plain Rattle の標準クレート構成で、ループ不変条件や停止性の尺度を書くファイルはどれ？",
      choices: ["proofs/Invariants.antt", "src/loops.rs", "BUILD.bazel"],
      ans: 0,
      exp: "ソースコードを簡潔に保つため、ループ不変条件や measure は `proofs/Invariants.antt` に分離して書きます。",
    },
    {
      step: "Step 2",
      q: "関数に `#[total]` を付けたとき、コンパイル時に保証されることはどれ？",
      choices: [
        "println! などの IO を自由に呼べる",
        "パニックせず、かつ（スレッドが飢餓しない限り）必ず有限ステップで終了する",
        "オーバーフロー時に自動でラップアラウンドする",
      ],
      ans: 1,
      exp: "`#[total]` は「パニックしない（never_panics）＋必ず終了する」を約束します（ブロッキングの可能性があるため IO は不可、スタック枯渇等は除く）。",
    },
    {
      step: "Step 3",
      q: "Rattle の `Vec::at(&self, index: usize) -> &T` が実行時の境界チェックなしで安全に動かせる理由は？",
      choices: [
        "unsafe ブロックは検証が免除されるから",
        "呼び出し側が `requires { index < length self.now }` をコンパイル時に証明するため",
        "範囲外なら自動で 0 を返すから",
      ],
      ans: 1,
      exp: "Rattle では unsafe ブロックも証明対象です。呼び出し側が事前に境界内を証明するため、実行時チェックなしで安全になります。",
    },
    {
      step: "Step 4",
      q: "Plain Rattle で `struct Foo { x: u8 }` を作ったとき、`#[derive(Drop)]` を付けないとどうなる？",
      choices: [
        "デフォルトで線形型（Linear）になり、スコープ終了時にうっかり捨てるとコンパイルエラーになる",
        "自動で Copy トレイトが付く",
        "実行時にガベージコレクションされる",
      ],
      ans: 0,
      exp: "Rattle の型はデフォルトで線形型（ちょうど 1 回消費が必要）です。Rust のように自動破棄したい場合は `#[derive(Drop)]` を付けます。",
    },
    {
      step: "Step 5",
      q: "`count_above` のループ不変条件で、結果の等式に加えて `now.count + length now.x-iterator ≤ length now.readings.now` も書く理由は？",
      choices: [
        "ループを高速化するため",
        "`count += 1` が整数オーバーフローしないことを証明するため",
        "メモリを解放するため",
      ],
      ans: 1,
      exp: "Plain Rattle では `count += 1` にもオーバーフローしない証明が必要です。残り要素数と合わせた上界を不変条件に入れることで証明できます。",
    },
    {
      step: "Step 6",
      q: "AnTT（キュービカル型理論）において、`x ≡ y` のパス `p` と関数 `f` から `f x ≡ f y` を証明するコードは？",
      choices: ["λ i. f (p i)", "f(p) == true", "return f(p);"],
      ans: 0,
      exp: "道 `p` の上の各点 `p i`（`i` は 0 から 1 の区間変数）に `f` を適用する `λ i. f (p i)` だけで証明できます。",
    },
    {
      step: "Step 7",
      q: "Rattle の公式 Threat Model において、通常の契約だけでは「防げない（前提・範囲外）」と明記されているものはどれ？",
      choices: [
        "配列の範囲外アクセス",
        "符号なし整数のオーバーフロー",
        "スタックオーバーフローや CPU ハードウェア自体のバグ",
      ],
      ans: 2,
      exp: "公式 README / THREAT_MODEL.md に明記されている通り、スタックオーバーフローや物理 CPU/カーネルのバグ・FFI の先は保証範囲外です。",
    },
  ];

  function evaluateExercise(exerciseId, rawCode, ext) {
    const rules = SPECS[exerciseId] || [];
    const codeOnly = stripComments(rawCode, ext);
    const todoCount = (rawCode.match(/\bTODO\b/g) || []).length;
    const holeCount = (codeOnly.match(/=\s*\?/g) || []).length;
    const results = rules.map((r) => {
      const res = r.fn(codeOnly);
      return { label: r.label, ok: res.ok, hint: res.hint };
    });
    const passed = results.filter((r) => r.ok).length;
    return {
      passed,
      total: results.length,
      todoCount,
      holeCount,
      results,
    };
  }

  const exported = {
    SPECS,
    QUIZ_QUESTIONS,
    evaluateExercise,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = exported;
  } else {
    global.STUDY_RATTLE_CHECKER = exported;
  }
})(typeof window !== "undefined" ? window : globalThis);
