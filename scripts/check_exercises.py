#!/usr/bin/env python3
"""
Rattle 入門教材 学習用セルフチェッカー & 理解度クイズ CLI

使い方（macOS / Linux は `python3`、Windows は `python`）:
  python3 scripts/check_exercises.py            # 全演習（Step 2〜6）の進捗チェック
  python3 scripts/check_exercises.py --step 2   # 特定の Step だけチェック
  python3 scripts/check_exercises.py --quiz     # Step 0〜7 の理解度クイズに挑戦

※ 注意:
  これは Windows / macOS / Linux のいずれでも手軽に演習の進捗と構文ポイントを
  確認するための「学習用簡易セルフチェッカー」です（Python 3.8+ 標準ライブラリのみ使用）。
  本物の数学証明チェックを行う Rattle / AnTT コンパイラの使い方については
  steps/step07-x86-and-workflow.md を参照してください。
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent


def strip_comments(text: str, ext: str) -> str:
    """行コメント・ブロックコメントを除去する（簡易）。"""
    if ext == ".rt":
        text = re.sub(r"/\*[\s\S]*?\*/", "", text)
        text = re.sub(r"//.*", "", text)
        return text
    text = re.sub(r"\{-[\s\S]*?-\}", "", text)
    text = re.sub(r"--.*", "", text)
    return text


def extract_fn_header(code: str, fn_name: str) -> str:
    """
    `fn <fn_name>(...)` から関数本体の開始 `{` 直前までのヘッダ（属性・契約句含む）を抽出する。
    `requires { ... }` / `ensures { ... }` 内の `{ ... }` を読み飛ばすため、他関数へ跨ぐ誤マッチを防ぐ。
    """
    m = re.search(rf"(?:#\[[^\]]*\]\s*)*(?:pub\s+)?fn\s+{re.escape(fn_name)}\b", code)
    if not m:
        return ""
    start = m.start()
    pos = m.end()
    n = len(code)
    paren = 0
    while pos < n:
        ch = code[pos]
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
            if paren == 0:
                pos += 1
                break
        pos += 1

    while pos < n:
        brace_idx = code.find("{", pos)
        if brace_idx == -1:
            return code[start:]
        between = code[pos:brace_idx]
        if re.search(r"\b(?:requires|ensures|total_if|panics_only_if|canceled|spec)\b", between):
            depth = 1
            p = brace_idx + 1
            while p < n and depth > 0:
                if code[p] == "{":
                    depth += 1
                elif code[p] == "}":
                    depth -= 1
                p += 1
            pos = p
            continue
        return code[start:brace_idx]
    return code[start:]


def extract_fn_body(code: str, fn_name: str) -> str:
    """`fn <fn_name>` の関数本体 `{ ... }` を抽出する。"""
    header = extract_fn_header(code, fn_name)
    if not header:
        return ""
    idx = code.find(header)
    brace_start = code.find("{", idx + len(header))
    if brace_start == -1:
        return ""
    depth = 1
    p = brace_start + 1
    n = len(code)
    while p < n and depth > 0:
        if code[p] == "{":
            depth += 1
        elif code[p] == "}":
            depth -= 1
        p += 1
    return code[brace_start:p]


def extract_prove_blocks(body: str) -> str:
    """関数本体から `prove! { ... }` の中身だけを抽出する（Rust コード部の演算子誤検知を防ぐ）。"""
    blocks: List[str] = []
    for m in re.finditer(r"\bprove!\s*\{", body):
        p = m.end()
        depth = 1
        n = len(body)
        while p < n and depth > 0:
            if body[p] == "{":
                depth += 1
            elif body[p] == "}":
                depth -= 1
            p += 1
        blocks.append(body[m.end():p - 1])
    return "\n".join(blocks)


def extract_struct_block(code: str, struct_name: str) -> str:
    """属性付きの `struct <struct_name> { ... }` ブロックを抽出する。"""
    m = re.search(rf"(?:#\[[^\]]*\]\s*)*(?:pub\s+)?struct\s+{re.escape(struct_name)}\b", code)
    if not m:
        return ""
    brace_start = code.find("{", m.end())
    if brace_start == -1:
        return ""
    depth = 1
    p = brace_start + 1
    n = len(code)
    while p < n and depth > 0:
        if code[p] == "{":
            depth += 1
        elif code[p] == "}":
            depth -= 1
        p += 1
    return code[m.start():p]


def extract_record_field(code: str, field_name: str) -> str:
    """AnTT の `record { field_name = ...; }` から指定フィールドの右辺を抽出する。"""
    m = re.search(rf"\b{re.escape(field_name)}\s*=\s*([^;}}]+)", code)
    return m.group(1).strip() if m else ""


def extract_clauses(header: str, kind: str) -> List[str]:
    """関数ヘッダから `requires { ... }` または `ensures { ... }` の中身をすべて抽出する。"""
    results: List[str] = []
    for m in re.finditer(rf"\b{kind}\b[^{{]*\{{", header):
        p = m.end()
        depth = 1
        n = len(header)
        while p < n and depth > 0:
            if header[p] == "{":
                depth += 1
            elif header[p] == "}":
                depth -= 1
            p += 1
        results.append(header[m.end():p - 1])
    return results


def check_antt_syntax_pitfalls(text: str) -> Optional[str]:
    """AnTT 契約句で初心者が陥りやすい構文ミスを検出して専用メッセージを返す。"""
    if re.search(r"<=|>=", text):
        return "⚠️ AnTT/Rattle の契約句では ASCII の `<=` / `>=` ではなく Unicode の `≤` を使ってください。"
    if re.search(r"&&|\|\|", text):
        return "⚠️ AnTT/Rattle の契約句では論理積・論理和に `&&` / `||` ではなく `×`（かつ）/ `⊎`（または）を使ってください。"
    if re.search(r"(?:[^\s(][≤≥≡×⊎]|[≤≥≡×⊎][^\s)])", text):
        return "⚠️ AnTT では演算子（`≤`・`≡`・`×` 等）の前後に必ず半角スペースを入れてください（例: `b ≤ a`）。"
    return None


@dataclass
class CheckItem:
    label: str
    checker: Callable[[str], Tuple[bool, str]]


@dataclass
class FileSpec:
    step: int
    rel_path: str
    items: List[CheckItem]


def check_clause(
    fn_name: str,
    kind: str,
    patterns: List[str],
    hint: str,
) -> Callable[[str], Tuple[bool, str]]:
    def _run(code: str) -> Tuple[bool, str]:
        header = extract_fn_header(code, fn_name)
        clauses = extract_clauses(header, kind)
        if not clauses:
            return False, hint
        joined = "\n".join(clauses)
        pitfall = check_antt_syntax_pitfalls(joined)
        if pitfall:
            return False, pitfall
        for pat in patterns:
            if not re.search(pat, joined, re.MULTILINE):
                return False, hint
        return True, ""

    return _run


def check_regex(
    pattern: str,
    hint: str,
    *,
    scope: Optional[Callable[[str], str]] = None,
    check_pitfalls: bool = False,
) -> Callable[[str], Tuple[bool, str]]:
    def _run(code: str) -> Tuple[bool, str]:
        target = scope(code) if scope else code
        if check_pitfalls:
            pitfall = check_antt_syntax_pitfalls(target)
            if pitfall:
                return False, pitfall
        if re.search(pattern, target, re.MULTILINE):
            return True, ""
        return False, hint

    return _run


def check_all_patterns(
    patterns: List[str],
    hint: str,
    *,
    scope: Callable[[str], str],
    check_pitfalls: bool = True,
) -> Callable[[str], Tuple[bool, str]]:
    """対象スコープ内で、複数パターンが（語順を問わず）すべて成立することを検証する。"""
    def _run(code: str) -> Tuple[bool, str]:
        target = scope(code)
        if not target:
            return False, hint
        if check_pitfalls:
            pitfall = check_antt_syntax_pitfalls(target)
            if pitfall:
                return False, pitfall
        for pat in patterns:
            if not re.search(pat, target, re.MULTILINE):
                return False, hint
        return True, ""

    return _run


SPECS: List[FileSpec] = [
    FileSpec(
        step=2,
        rel_path="step02_contracts/src/lib.rt",
        items=[
            CheckItem(
                "safe_sub の requires（アンダーフロー防止）",
                check_clause(
                    "safe_sub",
                    "requires",
                    [r"(?:\bb\s+≤\s+a\b|\ba\s+≥\s+b\b)"],
                    "safe_sub に `requires { b ≤ a }` を追加しましょう。",
                ),
            ),
            CheckItem(
                "safe_sub の ensures",
                check_clause(
                    "safe_sub",
                    "ensures",
                    [r"(?:\bresult\s+≡\s+a\s+-\s+b\b|\ba\s+-\s+b\s+≡\s+result\b)"],
                    "safe_sub に `ensures { result ≡ a - b }` を追加しましょう。",
                ),
            ),
            CheckItem(
                "midpoint の prove! 宣言",
                check_regex(
                    r"(?:left\s+\+\s+right|right\s+\+\s+left)\s+<\s+256",
                    "midpoint の本体に `prove! { left + right < 256 };` を書きましょう。",
                    scope=lambda c: extract_prove_blocks(extract_fn_body(c, "midpoint")),
                    check_pitfalls=True,
                ),
            ),
            CheckItem(
                "clamp の requires（lo ≤ hi）",
                check_clause(
                    "clamp",
                    "requires",
                    [r"(?:\blo\s+≤\s+hi\b|\bhi\s+≥\s+lo\b)"],
                    "clamp に `requires { lo ≤ hi }` を追加しましょう。",
                ),
            ),
            CheckItem(
                "clamp の ensures（specs.clamped 参照）",
                check_clause(
                    "clamp",
                    "ensures",
                    [r"(?:\bresult\s+≡\s+specs\.clamped\s+x\s+lo\s+hi\b|\bspecs\.clamped\s+x\s+lo\s+hi\s+≡\s+result\b)"],
                    "clamp に `ensures { result ≡ specs.clamped x lo hi }` を追加しましょう。",
                ),
            ),
        ],
    ),
    FileSpec(
        step=2,
        rel_path="step02_contracts/specs/Lib.antt",
        items=[
            CheckItem(
                "clamped の型シグネチャ（abbrev pub）",
                check_regex(
                    r"^\s*abbrev\s+pub\s+clamped\s*:\s*ℕ\s+→\s+ℕ\s+→\s+ℕ\s+→\s+ℕ",
                    "`abbrev pub clamped : ℕ → ℕ → ℕ → ℕ` をコメントアウト解除して定義しましょう。",
                ),
            ),
            CheckItem(
                "clamped の定義本体（cond と ltb）",
                check_regex(
                    r"^\s*clamped\s+\w+\s+\w+\s+\w+\s*=.*cond.*ltb",
                    "`clamped x lo hi = cond (ltb x lo) lo (cond (ltb hi x) hi x)` のように書きましょう。",
                ),
            ),
        ],
    ),
    FileSpec(
        step=3,
        rel_path="step03_safe_slice/src/lib.rt",
        items=[
            CheckItem(
                "first の requires（空でないスライス）",
                check_clause(
                    "first",
                    "requires",
                    [r"(?:\b0\s+<\s+length\s+xs\.now\b|\blength\s+xs\.now\s+>\s+0\b|\b1\s+≤\s+length\s+xs\.now\b)"],
                    "first に `requires { 0 < length xs.now }` を書きましょう。",
                ),
            ),
            CheckItem(
                "first の ensures（specs.IsAt）",
                check_clause(
                    "first",
                    "ensures",
                    [r"\bspecs\.IsAt\s+xs\.now\s+0\s+result\b"],
                    "first に `ensures { specs.IsAt xs.now 0 result }` を書きましょう。",
                ),
            ),
            CheckItem(
                "last の requires",
                check_clause(
                    "last",
                    "requires",
                    [r"(?:\b0\s+<\s+length\s+xs\.now\b|\blength\s+xs\.now\s+>\s+0\b|\b1\s+≤\s+length\s+xs\.now\b)"],
                    "last に `requires { 0 < length xs.now }` を書きましょう。",
                ),
            ),
            CheckItem(
                "last の ensures",
                check_clause(
                    "last",
                    "ensures",
                    [r"\bspecs\.IsAt\s+xs\.now\s+\(length\s+xs\.now\s+-\s+1\)\s+result\b"],
                    "last に `ensures { specs.IsAt xs.now (length xs.now - 1) result }` を書きましょう。",
                ),
            ),
            CheckItem(
                "subslice の requires（(start ≤ end) × (end ≤ length xs.now)）",
                check_clause(
                    "subslice",
                    "requires",
                    [r"\bstart\s+≤\s+end\b", r"\s×\s", r"\bend\s+≤\s+length\s+xs\.now\b"],
                    "subslice に `requires { (start ≤ end) × (end ≤ length xs.now) }` を書きましょう。",
                ),
            ),
            CheckItem(
                "subslice の ensures（result.now の長さ）",
                check_clause(
                    "subslice",
                    "ensures",
                    [r"(?:\blength\s+result\.now\s+≡\s+end\s+-\s+start\b|\bend\s+-\s+start\s+≡\s+length\s+result\.now\b)"],
                    "subslice に `ensures { length result.now ≡ end - start }` を書きましょう。",
                ),
            ),
        ],
    ),
    FileSpec(
        step=4,
        rel_path="step04_invariants/src/lib.rt",
        items=[
            CheckItem(
                "BoundedCounter に #[derive(Drop)] を付与",
                check_regex(
                    r"#\[derive\([^)]*Drop[^)]*\)\][\s\S]*?struct\s+BoundedCounter",
                    "Rattle の型はデフォルトで線形型なので `#[derive(Drop)]` を付けましょう。",
                    scope=lambda c: extract_struct_block(c, "BoundedCounter"),
                ),
            ),
            CheckItem(
                "BoundedCounter の ghost 型不変条件（count ≤ max）",
                check_regex(
                    r"ghost\s+within\s*:\s*\{[^}]*\bcount\s+≤\s+max\b[^}]*\}",
                    "構造体内に `ghost within: { count ≤ max },` を追加しましょう。",
                    scope=lambda c: extract_struct_block(c, "BoundedCounter"),
                    check_pitfalls=True,
                ),
            ),
            CheckItem(
                "BoundedCounter::increment の requires と ensures（count + 1 × max 不変）",
                lambda code: (
                    lambda r1, r2: (r1[0] and r2[0], r1[1] or r2[1])
                )(
                    check_clause(
                        "increment",
                        "requires",
                        [r"(?:\bself\.old\.count\s+<\s+self\.old\.max\b|\bself\.old\.max\s+>\s+self\.old\.count\b)"],
                        "increment に `requires { self.old.count < self.old.max }` を書きましょう。",
                    )(code),
                    check_clause(
                        "increment",
                        "ensures",
                        [
                            r"(?:\bself\.new\.count\s+≡\s+self\.old\.count\s+\+\s+1\b|\bself\.old\.count\s+\+\s+1\s+≡\s+self\.new\.count\b)",
                            r"\s×\s",
                            r"(?:\bself\.new\.max\s+≡\s+self\.old\.max\b|\bself\.old\.max\s+≡\s+self\.new\.max\b)",
                        ],
                        "increment に `ensures { (self.new.count ≡ self.old.count + 1) × (self.new.max ≡ self.old.max) }` を書きましょう。",
                    )(code),
                ),
            ),
            CheckItem(
                "Wallet::deposit の requires（u64 上界）と ensures（.old / .new）",
                lambda code: (
                    lambda r1, r2: (r1[0] and r2[0], r1[1] or r2[1])
                )(
                    check_clause(
                        "deposit",
                        "requires",
                        [
                            r"(?:self\.old\s+\+\s+amount|amount\s+\+\s+self\.old)\s+"
                            r"(?:<\s+(?:2\s+\^\s+64|18446744073709551616)\b|≤\s+(?:2\s+\^\s+64\s+-\s+1|18446744073709551615)\b)"
                        ],
                        "deposit に `requires { self.old + amount < 2 ^ 64 }`（または `≤ 18446744073709551615`）を書きましょう。",
                    )(code),
                    check_clause(
                        "deposit",
                        "ensures",
                        [r"(?:\bself\.new\s+≡\s+(?:self\.old\s+\+\s+amount|amount\s+\+\s+self\.old)\b|\b(?:self\.old\s+\+\s+amount|amount\s+\+\s+self\.old)\s+≡\s+self\.new\b)"],
                        "deposit に `ensures { self.new ≡ self.old + amount }` を書きましょう。",
                    )(code),
                ),
            ),
            CheckItem(
                "Wallet::withdraw の requires と ensures（.old / .new）",
                lambda code: (
                    lambda r1, r2: (r1[0] and r2[0], r1[1] or r2[1])
                )(
                    check_clause(
                        "withdraw",
                        "requires",
                        [r"(?:\bamount\s+≤\s+self\.old\b|\bself\.old\s+≥\s+amount\b)"],
                        "withdraw に `requires { amount ≤ self.old }` を書きましょう。",
                    )(code),
                    check_clause(
                        "withdraw",
                        "ensures",
                        [r"(?:\bself\.new\s+≡\s+self\.old\s+-\s+amount\b|\bself\.old\s+-\s+amount\s+≡\s+self\.new\b)"],
                        "withdraw に `ensures { self.new ≡ self.old - amount }` を書きましょう。",
                    )(code),
                ),
            ),
        ],
    ),
    FileSpec(
        step=5,
        rel_path="step05_loop_invariant/specs/Lib.antt",
        items=[
            CheckItem(
                "zeros の型シグネチャ（abbrev pub）",
                check_regex(
                    r"^\s*abbrev\s+pub\s+zeros\s*:\s*List\s+ℕ\s+→\s+ℕ",
                    "`abbrev pub zeros : List ℕ → ℕ` を定義しましょう。",
                ),
            ),
            CheckItem(
                "zeros の空リスト・再帰節",
                check_regex(
                    r"^\s*zeros\s*\[\]\s*=\s*(?:0|zero)\b[\s\S]*?^\s*zeros\s*\((\w+)\s+∷\s+(\w+)\)\s*=.*eqb.*zeros\s+\2",
                    "`zeros [] = 0` と `zeros (x ∷ rest) = cond (eqb x 0) 1 0 + zeros rest` を書きましょう。",
                ),
            ),
        ],
    ),
    FileSpec(
        step=5,
        rel_path="step05_loop_invariant/src/lib.rt",
        items=[
            CheckItem(
                "count_zeros の #[total] と ensures",
                lambda code: (
                    lambda r1, r2: (r1[0] and r2[0], r1[1] or r2[1])
                )(
                    check_regex(
                        r"#\[total\]",
                        "count_zeros に `#[total]` を付けましょう。",
                        scope=lambda c: extract_fn_header(c, "count_zeros"),
                    )(code),
                    check_clause(
                        "count_zeros",
                        "ensures",
                        [r"(?:\bresult\s+≡\s+specs\.zeros\s+bytes\.now\b|\bspecs\.zeros\s+bytes\.now\s+≡\s+result\b)"],
                        "count_zeros に `ensures { result ≡ specs.zeros bytes.now }` を付けましょう。",
                    )(code),
                ),
            ),
            CheckItem(
                "count_zeros_while の ensures",
                check_clause(
                    "count_zeros_while",
                    "ensures",
                    [r"(?:\bresult\s+≡\s+specs\.zeros\s+bytes\.now\b|\bspecs\.zeros\s+bytes\.now\s+≡\s+result\b)"],
                    "count_zeros_while に `ensures { result ≡ specs.zeros bytes.now }` を付けましょう。",
                ),
            ),
        ],
    ),
    FileSpec(
        step=5,
        rel_path="step05_loop_invariant/proofs/Invariants.antt",
        items=[
            CheckItem(
                "count_zeros の loop-x（結果保存 × オーバーフロー防止）",
                check_all_patterns(
                    [
                        r"^λ\s*now\.",
                        r"(?:now\.count\s+\+\s+zeros\s+now\.x-iterator\s+≡\s+zeros\s+now\.bytes\.now|zeros\s+now\.bytes\.now\s+≡\s+now\.count\s+\+\s+zeros\s+now\.x-iterator)",
                        r"\s×\s",
                        r"(?:now\.count\s+\+\s+length\s+now\.x-iterator|length\s+now\.x-iterator\s+\+\s+now\.count)\s+≤\s+length\s+now\.bytes\.now",
                    ],
                    "loop-x に `now.count + zeros now.x-iterator ≡ zeros now.bytes.now` と `now.count + length now.x-iterator ≤ length now.bytes.now` を `×` でつないで書きましょう。",
                    scope=lambda c: extract_record_field(c, "loop-x"),
                ),
            ),
            CheckItem(
                "count_zeros_while の loop-i 不変条件（結果保存 × オーバーフロー防止上界）",
                check_all_patterns(
                    [
                        r"^λ\s*now\.",
                        r"(?:now\.count\s+\+\s+zeros\s+\(drop\s+now\.i\s+now\.bytes\.now\)\s+≡\s+zeros\s+now\.bytes\.now|zeros\s+now\.bytes\.now\s+≡\s+now\.count\s+\+\s+zeros\s+\(drop\s+now\.i\s+now\.bytes\.now\))",
                        r"\s×\s[\s\S]*\s×\s",
                        r"\bnow\.count\s+≤\s+now\.i\b",
                        r"\bnow\.i\s+≤\s+length\s+now\.bytes\.now\b",
                    ],
                    "loop-i に `now.count + zeros (drop now.i now.bytes.now) ≡ zeros now.bytes.now`、`now.count ≤ now.i`、`now.i ≤ length now.bytes.now` の 3 つを `×` でつないで書きましょう。",
                    scope=lambda c: extract_record_field(c, "loop-i"),
                ),
            ),
            CheckItem(
                "count_zeros_while の停止性尺度 loop-i-measure",
                check_regex(
                    r"^λ\s*now\.\s*length\s+now\.bytes\s+-\s+now\.i\b",
                    "`loop-i-measure = λ now. length now.bytes - now.i;` を書きましょう。",
                    scope=lambda c: extract_record_field(c, "loop-i-measure"),
                ),
            ),
        ],
    ),
    FileSpec(
        step=6,
        rel_path="step06_antt_paths/Paths.antt",
        items=[
            CheckItem(
                "smaller の定義",
                check_regex(
                    r"^\s*smaller\s+x\s+y\s*=\s*cond\s*\((?:ltb\s+x\s+y\)\s+x\s+y|ltb\s+y\s+x\)\s+y\s+x)\b",
                    "`smaller x y = cond (ltb x y) x y`（または `cond (ltb y x) y x`）と書きましょう。",
                ),
            ),
            CheckItem(
                "my-refl（定数パス λ i. x）",
                check_regex(
                    r"^\s*my-refl\s*(?:\{x\s*=\s*x\}|\{x\})\s*=\s*λ\s*(?:\w+|_)\.\s*x\b",
                    "`my-refl {x = x} = λ i. x`（または `λ _. x`）と書きましょう。",
                ),
            ),
            CheckItem(
                "my-ap（λ i. f (p i)）",
                check_regex(
                    r"^\s*my-ap\s+f\s+p\s*=\s*λ\s*(\w+)\.\s*f\s*\(p\s+\1\)",
                    "`my-ap f p = λ i. f (p i)` と書きましょう。",
                ),
            ),
            CheckItem(
                "my-fun-ext（λ i x. h x i）",
                check_regex(
                    r"^\s*my-fun-ext\s+h\s*=\s*λ\s*(\w+)\s+(\w+)\.\s*h\s+\2\s+\1\b",
                    "`my-fun-ext h = λ i x. h x i` と書きましょう。",
                ),
            ),
            CheckItem(
                "pair-path（λ i. (p i, q i)）",
                check_regex(
                    r"^\s*pair-path\s+p\s+q\s*=\s*λ\s*(\w+)\.\s*\(p\s+\1,\s*q\s+\1\)",
                    "`pair-path p q = λ i. (p i, q i)` と書きましょう。",
                ),
            ),
        ],
    ),
]


QUIZ_QUESTIONS = [
    {
        "step": "Step 0",
        "q": "Rattle で検証済みビルドが通ったとき、人間が正しさを確認するために読む必要がある場所はどれ？",
        "choices": [
            "1. proofs/ にある全証明スクリプトの 1 行 1 行",
            "2. 関数の契約（requires/ensures）、specs/（仕様・import する lemmas/ 含む）、BUILD.bazel の公理・設定",
            "3. 生成された x86-64 アセンブリのバイナリ全体",
        ],
        "ans": "2",
        "exp": "信頼ベースが正しく機能する前提で、実装本体と proofs/ は AnTT が機械的にチェックするため、人間は短い「仕様・契約（import する lemmas/ 含む）と BUILD.bazel」のレビューに集中できます！",
    },
    {
        "step": "Step 1",
        "q": "Plain Rattle の標準クレート構成で、ループ不変条件や停止性の尺度を書くファイルはどれ？",
        "choices": [
            "1. proofs/Invariants.antt",
            "2. src/loops.rs",
            "3. BUILD.bazel",
        ],
        "ans": "1",
        "exp": "ソースコードを簡潔に保つため、ループ不変条件や measure は `proofs/Invariants.antt` に分離して書きます。",
    },
    {
        "step": "Step 2",
        "q": "関数に `#[total]` を付けたとき、コンパイル時に保証されることはどれ？",
        "choices": [
            "1. println! などの IO を自由に呼べる",
            "2. パニックせず、かつ（スレッドが飢餓しない限り）必ず有限ステップで終了する",
            "3. オーバーフロー時に自動でラップアラウンドする",
        ],
        "ans": "2",
        "exp": "`#[total]` は「パニックしない（never_panics）＋必ず終了する」を約束します（ブロッキングの可能性があるため IO は不可、スタック枯渇等は除く）。",
    },
    {
        "step": "Step 3",
        "q": "Rattle の `Vec::at(&self, index: usize) -> &T` が実行時の境界チェックなしで安全に動かせる理由は？",
        "choices": [
            "1. unsafe ブロックは検証が免除されるから",
            "2. 呼び出し側が `requires { index < length self.now }` をコンパイル時に証明するため",
            "3. 範囲外なら自動で 0 を返すから",
        ],
        "ans": "2",
        "exp": "Rattle では unsafe ブロックも証明対象です！呼び出し側が事前に境界内を証明するため、実行時チェックなしで安全になります。",
    },
    {
        "step": "Step 4",
        "q": "Plain Rattle で `struct Foo { x: u8 }` を作ったとき、`#[derive(Drop)]` を付けないとどうなる？",
        "choices": [
            "1. デフォルトで線形型（Linear）になり、スコープ終了時にうっかり捨てるとコンパイルエラーになる",
            "2. 自動で Copy トレイトが付く",
            "3. 実行時にガベージコレクションされる",
        ],
        "ans": "1",
        "exp": "Rattle の型はデフォルトで線形型（ちょうど 1 回消費が必要）です。Rust のように自動破棄したい場合は `#[derive(Drop)]` を付けます。",
    },
    {
        "step": "Step 5",
        "q": "`count_above` のループ不変条件で、結果の等式に加えて `now.count + length now.x-iterator ≤ length now.readings.now` も書く理由は？",
        "choices": [
            "1. ループを高速化するため",
            "2. `count += 1` が整数オーバーフローしないことを証明するため",
            "3. メモリを解放するため",
        ],
        "ans": "2",
        "exp": "Plain Rattle では `count += 1` にもオーバーフローしない証明が必要です！残り要素数と合わせた上界を不変条件に入れることで証明できます。",
    },
    {
        "step": "Step 6",
        "q": "AnTT（キュービカル型理論）において、`x ≡ y` のパス `p` と関数 `f` から `f x ≡ f y` を証明するコードは？",
        "choices": [
            "1. λ i. f (p i)",
            "2. f(p) == true",
            "3. return f(p);",
        ],
        "ans": "1",
        "exp": "道 `p` の上の各点 `p i`（`i` は 0 から 1 の区間変数）に `f` を適用する `λ i. f (p i)` だけで証明できます！",
    },
    {
        "step": "Step 7",
        "q": "Rattle の公式 Threat Model において、通常の契約だけでは「防げない（前提・範囲外）」と明記されているものはどれ？",
        "choices": [
            "1. 配列の範囲外アクセス",
            "2. 符号なし整数のオーバーフロー",
            "3. スタックオーバーフローや CPU ハードウェア自体のバグ",
        ],
        "ans": "3",
        "exp": "公式 README / THREAT_MODEL.md に明記されている通り、スタックオーバーフローや物理 CPU/カーネルのバグ・FFI の先は保証範囲外です。",
    },
]


def check_target(base_dir: Path, step_filter: Optional[int]) -> int:
    print("=" * 68)
    print(f"Rattle 入門 セルフチェッカー（対象フォルダ: {base_dir.relative_to(ROOT)}/）")
    print("※ 学習用の簡易チェックです（本物の証明検証は AnTT/Rattle を使用します）")
    print("=" * 68)

    selected = [s for s in SPECS if step_filter is None or s.step == step_filter]
    if not selected:
        print(f"Step {step_filter} に対応する演習ファイルはありません（演習は Step 2〜6 です）。")
        return 1

    total_rules = 0
    passed_rules = 0
    remaining_todos = 0

    for spec in selected:
        file_path = base_dir / spec.rel_path
        print(f"\n[Step {spec.step}] {spec.rel_path}")
        if not file_path.exists():
            print(f"  ❌ ファイルが見つかりません: {file_path}")
            total_rules += len(spec.items)
            continue

        raw = file_path.read_text(encoding="utf-8")
        code_only = strip_comments(raw, file_path.suffix)

        todo_count = len(re.findall(r"\bTODO\b", raw))
        hole_count = len(re.findall(r"=\s*\?", code_only))
        if todo_count > 0 or hole_count > 0:
            remaining_todos += todo_count + hole_count
            print(f"  ℹ️  未処理の目印: TODO={todo_count} 件, 穴 `?`={hole_count} 件")

        for item in spec.items:
            total_rules += 1
            ok, msg = item.checker(code_only)
            if ok:
                passed_rules += 1
                print(f"  ✅ {item.label}")
            else:
                print(f"  ⬜ {item.label}")
                print(f"      💡 ヒント: {msg}")

    print("\n" + "-" * 68)
    print(f"結果: {passed_rules} / {total_rules} 項目クリア！")
    if passed_rules == total_rules and remaining_todos == 0:
        print("🎉 完璧です！solutions/ の解説とも見比べて理解を定着させましょう！")
        return 0
    if passed_rules == total_rules:
        print("👏 すべてのチェック項目をクリアしました！（残りの TODO コメントも整理できます）")
        return 0
    print("💪 まだ未完の項目があります。ヒントや steps/ の解説を見ながら埋めてみましょう！")
    return 1


def run_quiz() -> int:
    print("=" * 68)
    print("Rattle 入門 理解度ミニクイズ（全 8 問：Step 0 〜 Step 7）")
    print("=" * 68)
    score = 0
    for idx, item in enumerate(QUIZ_QUESTIONS, start=1):
        print(f"\nQ{idx} [{item['step']}] {item['q']}")
        for c in item["choices"]:
            print(f"   {c}")
        try:
            ans = input("番号を入力 (1/2/3, q で終了): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nクイズを終了しました。")
            return 0
        if ans.lower() == "q":
            print("クイズを中断しました。")
            return 0
        if ans == item["ans"]:
            score += 1
            print(f"  ✅ 正解！ {item['exp']}")
        else:
            print(f"  ❌ 不正解（正解は {item['ans']}）。{item['exp']}")

    print("\n" + "=" * 68)
    print(f"最終スコア: {score} / {len(QUIZ_QUESTIONS)} 問正解！")
    if score == len(QUIZ_QUESTIONS):
        print("🏆 全問正解！Rattle の基礎バッチリです！Step 7 の公式コード読解にも挑戦してみましょう！")
    elif score >= 6:
        print("👍 素晴らしい理解度です！間違えた Step を軽く復習すれば完璧です。")
    else:
        print("📘 README の図解と該当 Step のページを見直して、もう一度チャレンジしてみましょう！")
    return 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Rattle 入門教材 セルフチェッカー & クイズ")
    parser.add_argument("--step", type=int, choices=[2, 3, 4, 5, 6], help="チェックする Step 番号 (2-6)")
    parser.add_argument("--quiz", action="store_true", help="Step 0〜7 の理解度クイズを起動")
    parser.add_argument(
        "--check-solutions",
        action="store_true",
        help="解答例（solutions/）に対してチェッカーを実行（動作確認用）",
    )
    args = parser.parse_args()

    if args.quiz:
        return run_quiz()

    target_dir = ROOT / ("solutions" if args.check_solutions else "exercises")
    return check_target(target_dir, args.step)


if __name__ == "__main__":
    sys.exit(main())
