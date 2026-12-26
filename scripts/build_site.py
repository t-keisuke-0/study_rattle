#!/usr/bin/env python3
"""
Build static data bundle (`site/data.js`) for the mobile-friendly GitHub Pages study app.
Uses Python 3 standard library only (zero external dependencies).

Usage:
  python3 scripts/build_site.py
"""

from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "site"
LESSONS_DIR = ROOT / "lessons"
BASE_URL = "https://t-keisuke-0.github.io/study_rattle"

STEP_DESCRIPTIONS = {
    0: "Anthropic が公開した形式検証プログラミング言語 Rattle とは何か。従来のテストと形式検証の違い、Rattle・AnTT・x86-model の 3 大コンポーネントを図解で解説。",
    1: "Rattle クレートで実装(src/)・仕様(specs/)・証明(proofs/)を 3 フォルダに分ける理由と、既存 Rust から移行できる Rust 方言（Dialect）を解説。",
    2: "Rattle の契約プログラミングの基本。#[total]・事前条件 requires・事後条件 ensures・証明義務（Proof Obligation）・prove! の書き方を具体例と演習で学ぶ。",
    3: "Rust の配列境界チェックを Rattle でゼロコスト化する仕組み。不変参照の .now、公式 Vec::at、検証付き unsafe ブロックの考え方を図解で解説。",
    4: "可変参照 &mut の契約に使う .old / .new、ghost フィールドによる型不変条件、Rattle 既定の線形型と #[derive(Drop)] を学ぶ。",
    5: "ループの正しさと停止性を証明するループ不変条件（Loop Invariant）と停止性の尺度（measure）を proofs/Invariants.antt の実例で解説。",
    6: "証明チェッカー AnTT の基礎入門。依存型、キュービカル型理論のパス型 ≡、ホール ?、auto などのタクティクを具体例と演習で学ぶ。",
    7: "中間表現 MIR から O3 最適化込みバックエンド・x86-model 経由で ELF バイナリまで検証する流れ、信頼ベース（TCB）、実機ビルド手順、AI 連携ワークフローを解説。",
}

STEP_FILES = [
    (0, "steps/step00-overview.md", "全体像と形式検証", "10分"),
    (1, "steps/step01-project-structure.md", "3フォルダ分離と方言", "15分"),
    (2, "steps/step02-contracts.md", "契約の基本", "20分"),
    (3, "steps/step03-memory-safety.md", "ゼロコスト境界証明", "20分"),
    (4, "steps/step04-mutable-state.md", "&mut・不変条件・線形型", "25分"),
    (5, "steps/step05-loops-and-invariants.md", "ループ不変条件と尺度", "25分"),
    (6, "steps/step06-antt-basics.md", "証明チェッカー AnTT", "25分"),
    (7, "steps/step07-x86-and-workflow.md", "MIR→x86・実機・AI連携", "20分"),
]

EXERCISE_META = [
    {
        "id": "step02_contracts/src/lib.rt",
        "step": 2,
        "title": "Step 2：契約の記述（lib.rt）",
        "subtitle": "safe_sub・midpoint (prove!)・clamp の requires / ensures",
        "example_dir": "examples/step02_max",
    },
    {
        "id": "step02_contracts/specs/Lib.antt",
        "step": 2,
        "title": "Step 2：仕様定義（specs/Lib.antt）",
        "subtitle": "clamped の型シグネチャと本体定義",
        "example_dir": "examples/step02_max",
    },
    {
        "id": "step03_safe_slice/src/lib.rt",
        "step": 3,
        "title": "Step 3：安全なスライス契約（lib.rt）",
        "subtitle": "first・last・subslice の境界証明と長さ保証",
        "example_dir": "examples/step03_safe_vec",
    },
    {
        "id": "step04_invariants/src/lib.rt",
        "step": 4,
        "title": "Step 4：型不変条件と &mut（lib.rt）",
        "subtitle": "BoundedCounter（Drop・ghost）と Wallet（.old / .new）",
        "example_dir": "examples/step04_even_and_stack",
    },
    {
        "id": "step05_loop_invariant/specs/Lib.antt",
        "step": 5,
        "title": "Step 5：再帰仕様（specs/Lib.antt）",
        "subtitle": "zeros : List ℕ → ℕ の定義",
        "example_dir": "examples/step05_count_above",
    },
    {
        "id": "step05_loop_invariant/src/lib.rt",
        "step": 5,
        "title": "Step 5：ループ関数の契約（lib.rt）",
        "subtitle": "count_zeros・count_zeros_while の #[total] と ensures",
        "example_dir": "examples/step05_count_above",
    },
    {
        "id": "step05_loop_invariant/proofs/Invariants.antt",
        "step": 5,
        "title": "Step 5：ループ不変条件と尺度（Invariants.antt）",
        "subtitle": "loop-x・loop-i・loop-i-measure",
        "example_dir": "examples/step05_count_above",
    },
    {
        "id": "step06_antt_paths/Paths.antt",
        "step": 6,
        "title": "Step 6：AnTT の仕様とパス証明（Paths.antt）",
        "subtitle": "smaller・my-refl・my-ap・my-fun-ext・pair-path",
        "example_dir": "examples/step06_antt_paths",
    },
]

STEP_LINK_MAP = {
    "step00-overview.md": "#step/0",
    "step01-project-structure.md": "#step/1",
    "step02-contracts.md": "#step/2",
    "step03-memory-safety.md": "#step/3",
    "step04-mutable-state.md": "#step/4",
    "step05-loops-and-invariants.md": "#step/5",
    "step06-antt-basics.md": "#step/6",
    "step07-x86-and-workflow.md": "#step/7",
}

EXERCISE_LINK_MAP = {
    "step02_contracts": "#exercise/step02_contracts/src/lib.rt",
    "step03_safe_slice": "#exercise/step03_safe_slice/src/lib.rt",
    "step04_invariants": "#exercise/step04_invariants/src/lib.rt",
    "step05_loop_invariant": "#exercise/step05_loop_invariant/src/lib.rt",
    "step06_antt_paths": "#exercise/step06_antt_paths/Paths.antt",
}


def rewrite_href(url: str) -> tuple[str, bool]:
    """Return (rewritten_url, is_external)."""
    if url.startswith("http://") or url.startswith("https://"):
        return url, True
    clean = url.split("#")[0]
    for fname, route in STEP_LINK_MAP.items():
        if clean.endswith(fname):
            return route, False
    if clean.endswith("README.md"):
        return "#home", False
    if clean.endswith("glossary.md"):
        return "#glossary", False
    # Exercise / solution links -> route into interactive exercise tab
    for key, route in EXERCISE_LINK_MAP.items():
        if f"exercises/{key}/specs/Lib.antt" in clean:
            return f"#exercise/{key}/specs/Lib.antt", False
        if f"exercises/{key}/proofs/Invariants.antt" in clean:
            return f"#exercise/{key}/proofs/Invariants.antt", False
        if f"exercises/{key}" in clean or f"solutions/{key}" in clean:
            return route, False
    # Examples links -> point to GitHub or relevant exercise sample
    if "examples/" in clean:
        sub = clean.split("examples/", 1)[1].rstrip("/")
        gh_url = f"https://github.com/t-keisuke-0/study_rattle/tree/main/examples/{sub}"
        if "." in Path(sub).name:
            gh_url = f"https://github.com/t-keisuke-0/study_rattle/blob/main/examples/{sub}"
        return gh_url, True
    return url, False


def render_inline(text: str) -> str:
    """Render inline markdown (code spans, images, links, bold, italic)."""
    placeholders: list[str] = []

    def stash(html_str: str) -> str:
        idx = len(placeholders)
        placeholders.append(html_str)
        return f"\x00PH{idx}\x00"

    # 1. Inline code
    def repl_code(m: re.Match[str]) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`]+)`", repl_code, text)

    # 2. Inline HTML tags we want to preserve (<code>, <br>, etc.)
    def repl_html(m: re.Match[str]) -> str:
        return stash(m.group(0))

    text = re.sub(r"</?(?:code|br|sup|sub|strong|em)\b[^>]*>", repl_html, text)

    # 3. Images ![alt](src)
    def repl_img(m: re.Match[str]) -> str:
        alt = html.escape(m.group(1))
        src = m.group(2)
        if src.startswith("../assets/"):
            src = "./assets/" + src[len("../assets/"):]
        return stash(
            f'<figure class="diagram-card">'
            f'<img src="{html.escape(src)}" alt="{alt}" loading="lazy" class="zoomable-svg" />'
            f'<figcaption class="diagram-caption">{alt} <span class="zoom-hint">タップで拡大</span></figcaption>'
            f'</figure>'
        )

    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_img, text)

    # 4. Links [label](url) - allow stashed placeholders inside label
    def repl_link(m: re.Match[str]) -> str:
        label_raw = m.group(1)
        url_raw = m.group(2)
        href, is_ext = rewrite_href(url_raw)
        # Render bold/italic inside label
        label_html = render_emphasis(html.escape(label_raw))
        attrs = ' target="_blank" rel="noopener noreferrer" class="ext-link"' if is_ext else ' class="int-link"'
        return stash(f'<a href="{html.escape(href)}"{attrs}>{label_html}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    # 5. Escape remaining plain text, then apply emphasis
    text = html.escape(text)
    text = render_emphasis(text)

    # 6. Restore placeholders (potentially nested once for code inside links)
    for _ in range(3):
        def unstash(m: re.Match[str]) -> str:
            return placeholders[int(m.group(1))]
        new_text = re.sub(r"\x00PH(\d+)\x00", unstash, text)
        if new_text == text:
            break
        text = new_text

    return text


def render_emphasis(escaped: str) -> str:
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    return escaped


def parse_table(lines: list[str], start: int) -> tuple[str, int]:
    """Parse GFM pipe table starting at `start`."""
    rows: list[list[str]] = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        rows.append(row)
        i += 1
    if len(rows) < 2:
        return f"<p>{render_inline(lines[start])}</p>", start + 1
    header = rows[0]
    align_cells = rows[1]
    aligns: list[str] = []
    for ac in align_cells:
        s = ac.strip()
        if s.startswith(":") and s.endswith(":"):
            aligns.append("center")
        elif s.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    body_rows = rows[2:]
    out = ['<div class="table-wrap"><table><thead><tr>']
    for idx, cell in enumerate(header):
        al = aligns[idx] if idx < len(aligns) else "left"
        out.append(f'<th style="text-align:{al}">{render_inline(cell)}</th>')
    out.append("</tr></thead><tbody>")
    for r in body_rows:
        out.append("<tr>")
        for idx, cell in enumerate(r):
            al = aligns[idx] if idx < len(aligns) else "left"
            out.append(f'<td style="text-align:{al}">{render_inline(cell)}</td>')
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out), i


def md_to_html(md_text: str, strip_h1: bool = False, strip_nav_footer: bool = False) -> tuple[str, str]:
    """Convert Markdown subset used in study_rattle to clean HTML. Returns (h1_title, html)."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    h1_title = ""
    if lines and lines[0].startswith("# "):
        h1_title = lines[0][2:].strip()
        if strip_h1:
            lines = lines[1:]
    if strip_nav_footer:
        while lines and not lines[-1].strip():
            lines.pop()
        if lines and lines[-1].strip().startswith("⬅️"):
            lines.pop()
        while lines and (not lines[-1].strip() or lines[-1].strip() == "---"):
            lines.pop()
    return h1_title, render_blocks(lines)


def render_blocks(lines: list[str]) -> str:
    out: list[str] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Fenced code block
        m_fence = re.match(r"^```(\S*)\s*$", stripped)
        if m_fence:
            lang = m_fence.group(1) or "text"
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing ```
            code_str = "\n".join(code_lines)
            out.append(
                f'<div class="code-block">'
                f'<div class="code-header"><span class="code-lang">{html.escape(lang)}</span>'
                f'<button type="button" class="copy-btn" data-copy>コピー</button></div>'
                f'<pre><code class="lang-{html.escape(lang)}">{html.escape(code_str)}</code></pre>'
                f'</div>'
            )
            continue

        # <details> block (supports inline <details><summary>...</summary> or multi-line)
        if stripped.startswith("<details"):
            det_lines: list[str] = []
            depth = 0
            while i < n:
                cur = lines[i]
                det_lines.append(cur)
                depth += len(re.findall(r"<details\b", cur))
                depth -= len(re.findall(r"</details>", cur))
                i += 1
                if depth <= 0:
                    break
            raw_det = "\n".join(det_lines)
            m_sum = re.search(r"<summary[^>]*>(.*?)</summary>", raw_det, re.S)
            summary_html = m_sum.group(1).strip() if m_sum else "詳細を見る"
            inner = raw_det
            inner = re.sub(r"^<details[^>]*>", "", inner.strip())
            inner = re.sub(r"</details>\s*$", "", inner)
            if m_sum:
                inner = inner.replace(m_sum.group(0), "", 1)
            inner_html = render_blocks(inner.split("\n"))
            out.append(f'<details class="study-details"><summary>{summary_html}</summary><div class="details-body">{inner_html}</div></details>')
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            out.append(f"<h{lvl}>{render_inline(m_h.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # Blockquote (supports nested tables, lists, GitHub alerts)
        if stripped.startswith(">"):
            bq_lines: list[str] = []
            while i < n and (lines[i].strip().startswith(">") or (lines[i].strip() == "" and i + 1 < n and lines[i + 1].strip().startswith(">"))):
                cur = lines[i].strip()
                if cur.startswith(">"):
                    cur = cur[1:]
                    if cur.startswith(" "):
                        cur = cur[1:]
                bq_lines.append(cur)
                i += 1
            cls = "study-quote"
            if bq_lines and re.match(r"^\[!(NOTE|IMPORTANT|WARNING|TIP)\]$", bq_lines[0].strip()):
                kind = bq_lines[0].strip()[2:-1].lower()
                cls = f"study-callout callout-{kind}"
                bq_lines = bq_lines[1:]
            elif bq_lines and bq_lines[0].startswith("🎯"):
                cls = "study-callout callout-goal"
            elif bq_lines and bq_lines[0].startswith("📘"):
                cls = "study-callout callout-vocab"
            inner_html = render_blocks(bq_lines)
            out.append(f'<blockquote class="{cls}">{inner_html}</blockquote>')
            continue

        # Table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            tbl_html, i = parse_table(lines, i)
            out.append(tbl_html)
            continue

        # Unordered or ordered list
        if re.match(r"^(?:[-*]|\d+\.)\s+", stripped):
            is_ol = bool(re.match(r"^\d+\.\s+", stripped))
            tag = "ol" if is_ol else "ul"
            items_html: list[str] = []
            while i < n:
                cur_s = lines[i].strip()
                m_li = re.match(r"^(\d+\.|[-*])\s+(.*)$", cur_s)
                if not m_li:
                    break
                cur_ol = m_li.group(1).endswith(".")
                if cur_ol != is_ol:
                    break
                li_lines = [m_li.group(2)]
                i += 1
                # Collect indented continuation lines (nested bullets, quotes, paragraphs)
                while i < n:
                    nxt = lines[i]
                    if nxt.strip() == "":
                        if i + 1 < n and (nxt_ind := re.match(r"^(\s+)", lines[i + 1])) and len(nxt_ind.group(1)) >= 2:
                            li_lines.append("")
                            i += 1
                            continue
                        break
                    if re.match(r"^(\s{2,})", nxt):
                        li_lines.append(re.sub(r"^\s{2,4}", "", nxt))
                        i += 1
                        continue
                    break
                if len(li_lines) == 1:
                    items_html.append(f"<li>{render_inline(li_lines[0])}</li>")
                else:
                    first = render_inline(li_lines[0])
                    rest = render_blocks(li_lines[1:])
                    items_html.append(f"<li>{first}{rest}</li>")
            out.append(f"<{tag}>{''.join(items_html)}</{tag}>")
            continue

        # Standalone image paragraph
        if re.match(r"^!\[[^\]]*\]\([^)]+\)$", stripped):
            out.append(render_inline(stripped))
            i += 1
            continue

        # Regular paragraph
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith(("#", ">", "```", "|", "<details", "---"))
                or re.match(r"^(?:[-*]|\d+\.)\s+", nxt)
                or re.match(r"^!\[[^\]]*\]\([^)]+\)$", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        out.append(f"<p>{'<br />'.join(render_inline(pl) for pl in para_lines)}</p>")

    return "\n".join(out)


def parse_glossary() -> dict:
    """Parse docs/glossary.md into searchable cards + rendered sections."""
    text = (ROOT / "docs/glossary.md").read_text(encoding="utf-8")
    sections = re.split(r"(?m)^### ", text)
    entries = []
    # Split off the trailing symbol table section if present
    symbol_table_html = ""
    m_sym = re.search(r"(?m)^## 🔣[^\n]*\n([\s\S]+)$", text)
    if m_sym:
        symbol_table_html = render_blocks(m_sym.group(1).strip().split("\n"))
    for block in sections[1:]:
        lines = block.split("\n")
        title = lines[0].strip()
        body_lines = []
        for l in lines[1:]:
            if l.startswith("## "):
                break
            body_lines.append(l)
        body_md = "\n".join(body_lines).strip()
        # Strip trailing horizontal rules
        body_md = re.sub(r"\n---\s*$", "", body_md).strip()
        body_html = render_blocks(body_md.split("\n"))
        plain_search = re.sub(r"[`*_#\[\]()]", " ", f"{title} {body_md}").lower()
        entries.append({
            "title": title,
            "html": body_html,
            "search": plain_search,
        })
    return {
        "entries": entries,
        "symbolsHtml": symbol_table_html,
    }


def load_example_files(example_dir: str) -> list[dict]:
    base = ROOT / example_dir
    out = []
    for p in sorted(base.rglob("*")):
        if p.is_file():
            rel = p.relative_to(base).as_posix()
            out.append({
                "path": f"{example_dir}/{rel}",
                "content": p.read_text(encoding="utf-8"),
            })
    return out


def rewrite_for_lesson_page(html_str: str) -> str:
    """Adjust asset and internal route hrefs for static pages under lessons/."""
    # Asset paths: ./assets/... -> ../assets/...
    html_str = html_str.replace('src="./assets/', 'src="../assets/')
    # Internal SPA hashes -> dedicated static pages or parent SPA hashes
    html_str = re.sub(r'href="#step/(\d+)"', lambda m: f'href="./step0{m.group(1)}.html"', html_str)
    html_str = html_str.replace('href="#glossary"', 'href="./glossary.html"')
    html_str = html_str.replace('href="#home"', 'href="../index.html"')
    html_str = html_str.replace('href="#exercises"', 'href="../index.html#exercises"')
    html_str = html_str.replace('href="#quiz"', 'href="../index.html#quiz"')
    html_str = re.sub(r'href="#exercise/([^"]+)"', r'href="../index.html#exercise/\1"', html_str)
    return html_str


def write_lf(path: Path, text: str) -> None:
    """Write UTF-8 text using LF line endings consistently across OSes."""
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def strip_inline_code(text: str) -> str:
    """Remove Markdown inline backticks for plain-text titles and metadata."""
    return re.sub(r"`([^`]+)`", r"\1", text)


def format_inline_code(text: str) -> str:
    """Escape HTML and render Markdown inline backticks as <code> elements."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text))


def render_static_lesson_shell(
    *,
    page_title: str,
    meta_desc: str,
    canonical_url: str,
    json_ld: dict,
    active_tab: str,
    active_step: int,
    steps_data: list[dict],
    main_html: str,
) -> str:
    side_steps = "\n".join(
        f'        <a href="./step0{s["step"]}.html" class="side-step-link{" active" if s["step"] == active_step else ""}">'
        f'<span>Step {s["step"]}：{html.escape(s["shortTitle"])}</span></a>'
        for s in steps_data
    )
    ld_json = json.dumps(json_ld, ensure_ascii=False)
    step_nav_href = f"./step0{active_step}.html" if active_step >= 0 else "./step00.html"

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}" />
  <link rel="canonical" href="{html.escape(canonical_url)}" />
  <link rel="icon" href="../assets/favicon.svg" type="image/svg+xml" />
  <meta name="theme-color" content="#0f172a" />
  <meta property="og:title" content="{html.escape(page_title)}" />
  <meta property="og:description" content="{html.escape(meta_desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{html.escape(canonical_url)}" />
  <meta property="og:site_name" content="Rattle 形式検証 入門ガイド（非公式日本語）" />
  <meta property="og:locale" content="ja_JP" />
  <meta property="og:image" content="{BASE_URL}/assets/og-image.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="Rattle 形式検証 入門ガイド（非公式日本語）— 図解・Step 0〜7・ブラウザ演習つき" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html.escape(page_title)}" />
  <meta name="twitter:description" content="{html.escape(meta_desc)}" />
  <meta name="twitter:image" content="{BASE_URL}/assets/og-image.png" />
  <link rel="stylesheet" href="../site/style.css" />
  <script type="application/ld+json">{ld_json}</script>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a href="../index.html" class="brand" aria-label="ホームへ戻る">
        <span class="brand-badge">Rattle</span>
        <span class="brand-title">入門ガイド <small>非公式</small></span>
      </a>
      <div class="topbar-actions">
        <a href="../index.html{f'#step/{active_step}' if active_step >= 0 else '#glossary'}" class="btn btn-outline btn-sm" style="min-height:32px;padding:4px 10px;font-size:12px;">アプリ版で開く</a>
        <button id="theme-toggle" type="button" class="icon-btn" aria-label="テーマ切替" title="ライト / ダーク切替">🌙</button>
      </div>
    </div>
  </header>

  <div class="layout">
    <aside class="sidebar" aria-label="メインナビゲーション">
      <nav class="side-nav">
        <a href="../index.html" class="side-link">🏠 ホーム・全体図解</a>
        <a href="../index.html#exercises" class="side-link">✏️ 穴埋め演習</a>
        <a href="../index.html#quiz" class="side-link">❓ 理解度クイズ</a>
        <a href="./glossary.html" class="side-link{" active" if active_tab == "glossary" else ""}">📘 用語集・記号表</a>
      </nav>
      <div class="side-section-label">ステップ解説（Step 0 〜 7）</div>
      <nav class="side-steps">
{side_steps}
      </nav>
      <div class="side-footer">
        <a href="https://github.com/t-keisuke-0/study_rattle" target="_blank" rel="noopener noreferrer">GitHub リポジトリ ↗</a>
        <a href="https://github.com/anthropics/rattle" target="_blank" rel="noopener noreferrer">公式 anthropics/rattle ↗</a>
      </div>
    </aside>

    <main class="main-content">
      {main_html}
      <footer class="site-footer">
        Unofficial study site — <a href="https://github.com/t-keisuke-0/study_rattle" target="_blank" rel="noopener noreferrer">t-keisuke-0/study_rattle</a> (Apache-2.0) ・
        Upstream: <a href="https://github.com/anthropics/rattle" target="_blank" rel="noopener noreferrer">anthropics/rattle</a>
      </footer>
    </main>
  </div>

  <nav class="bottom-nav" aria-label="モバイルナビゲーション">
    <a href="../index.html" class="bottom-link">
      <span class="bn-icon">🏠</span>
      <span class="bn-label">ホーム</span>
    </a>
    <a href="{step_nav_href}" class="bottom-link{" active" if active_tab == "step" else ""}">
      <span class="bn-icon">📖</span>
      <span class="bn-label">レッスン</span>
    </a>
    <a href="../index.html#exercises" class="bottom-link">
      <span class="bn-icon">✏️</span>
      <span class="bn-label">演習</span>
    </a>
    <a href="../index.html#quiz" class="bottom-link">
      <span class="bn-icon">❓</span>
      <span class="bn-label">クイズ</span>
    </a>
    <a href="./glossary.html" class="bottom-link{" active" if active_tab == "glossary" else ""}">
      <span class="bn-icon">📘</span>
      <span class="bn-label">用語集</span>
    </a>
  </nav>

  <div id="svg-modal" class="svg-modal" hidden role="dialog" aria-modal="true" aria-label="図解の拡大表示">
    <div class="svg-modal-bar">
      <span id="svg-modal-title" class="svg-modal-title"></span>
      <div class="svg-modal-controls">
        <button type="button" class="zoom-btn" data-zoom-scale="1">100%</button>
        <button type="button" class="zoom-btn active" data-zoom-scale="1.5">150%</button>
        <button type="button" class="zoom-btn" data-zoom-scale="2.2">220%</button>
        <button type="button" id="svg-modal-close" class="zoom-close" aria-label="閉じる">✕</button>
      </div>
    </div>
    <div class="svg-modal-body" id="svg-modal-body">
      <img id="svg-modal-img" src="" alt="" />
    </div>
  </div>

  <script>
  (function () {{
    var KEY = "study_rattle_state_v1";
    function loadTheme() {{
      try {{ var s = JSON.parse(localStorage.getItem(KEY) || "{{}}"); if (s.theme) return s.theme; }} catch (_) {{}}
      return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }}
    function setTheme(t) {{
      document.documentElement.setAttribute("data-theme", t);
      var b = document.getElementById("theme-toggle");
      if (b) b.textContent = t === "dark" ? "☀️" : "🌙";
    }}
    setTheme(loadTheme());
    var tBtn = document.getElementById("theme-toggle");
    if (tBtn) tBtn.addEventListener("click", function () {{
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      setTheme(next);
      try {{
        var s = JSON.parse(localStorage.getItem(KEY) || "{{}}");
        s.theme = next;
        localStorage.setItem(KEY, JSON.stringify(s));
      }} catch (_) {{}}
    }});
    var modal = document.getElementById("svg-modal");
    var mImg = document.getElementById("svg-modal-img");
    var mTitle = document.getElementById("svg-modal-title");
    var z = 1.5;
    function applyZ() {{
      var baseW = Math.min(window.innerWidth - 32, 960);
      mImg.style.width = Math.round(Math.max(baseW, 640) * z) + "px";
      document.querySelectorAll(".zoom-btn").forEach(function (b) {{
        b.classList.toggle("active", Number(b.getAttribute("data-zoom-scale")) === z);
      }});
    }}
    document.addEventListener("click", function (ev) {{
      var cBtn = ev.target.closest("[data-copy]");
      if (cBtn) {{
        var pre = cBtn.closest(".code-block") && cBtn.closest(".code-block").querySelector("pre code");
        if (pre && navigator.clipboard) {{
          navigator.clipboard.writeText(pre.textContent || "").then(function () {{
            cBtn.textContent = "コピー済み ✓";
            setTimeout(function () {{ cBtn.textContent = "コピー"; }}, 1500);
          }});
        }}
        return;
      }}
      var img = ev.target.closest(".zoomable-svg");
      if (img) {{
        mImg.src = img.getAttribute("src");
        mImg.alt = img.getAttribute("alt") || "";
        mTitle.textContent = img.getAttribute("alt") || "図解";
        z = window.innerWidth < 640 ? 1.5 : 1;
        modal.hidden = false;
        document.body.style.overflow = "hidden";
        applyZ();
        return;
      }}
      var zBtn = ev.target.closest(".zoom-btn");
      if (zBtn) {{ z = Number(zBtn.getAttribute("data-zoom-scale")); applyZ(); }}
    }});
    function closeM() {{ modal.hidden = true; document.body.style.overflow = ""; }}
    document.getElementById("svg-modal-close").addEventListener("click", closeM);
    modal.addEventListener("click", function (ev) {{ if (ev.target === document.getElementById("svg-modal-body")) closeM(); }});
    document.addEventListener("keydown", function (ev) {{ if (ev.key === "Escape" && !modal.hidden) closeM(); }});
  }})();
  </script>
</body>
</html>
"""


def build_seo_artifacts(steps_data: list[dict], exercises_data: list[dict], glossary_data: dict) -> None:
    """Generate crawlable static lesson HTML pages (lessons/*.html), sitemap.xml, and robots.txt."""
    LESSONS_DIR.mkdir(parents=True, exist_ok=True)
    sitemap_urls: list[tuple[str, str]] = [(f"{BASE_URL}/", "1.0")]

    for s in steps_data:
        num = s["step"]
        step_exercises = [e for e in exercises_data if e["step"] == num]
        pills = "".join(
            f'<a href="./step0{x["step"]}.html" class="step-pill{" active" if x["step"] == num else ""}">S{x["step"]}</a>'
            for x in steps_data
        )
        prev_href = f"./step0{num - 1}.html" if num > 0 else "../index.html"
        prev_label = f"← Step {num - 1}" if num > 0 else "← ホーム"
        next_href = f"./step0{num + 1}.html" if num < len(steps_data) - 1 else "../index.html#quiz"
        next_label = f"Step {num + 1} →" if num < len(steps_data) - 1 else "クイズで総仕上げ →"
        ex_btn = (
            f'<a href="../index.html#exercise/{step_exercises[0]["id"]}" class="btn btn-primary">'
            f'✏️ スマホで Step {num} の演習を解く（{len(step_exercises)} ファイル）</a>'
            if step_exercises
            else ""
        )
        body_html = rewrite_for_lesson_page(s["html"])
        plain_title = strip_inline_code(s["title"])
        main_html = f"""
      <div class="step-pills" role="navigation" aria-label="ステップ切替">{pills}</div>
      <article class="article">
        <div class="unofficial-banner">
          <strong>⚠️ 非公式の個人学習用ガイド</strong>：Anthropic PBC とは無関係の学習教材です。進捗保存や穴埋め演習は <a href="../index.html#step/{num}">アプリ版</a> で利用できます。
        </div>
        <h1>{format_inline_code(s["title"])}</h1>
        {body_html}
        <div class="step-actions">
          {ex_btn}
          <a href="../index.html#step/{num}" class="btn btn-outline">📱 進捗チェック付きアプリ版で開く</a>
          <div class="step-nav-row">
            <a href="{prev_href}" class="btn btn-outline btn-sm">{prev_label}</a>
            <a href="{next_href}" class="btn btn-outline btn-sm">{next_label}</a>
          </div>
        </div>
      </article>"""

        canonical = f"{BASE_URL}/lessons/step0{num}.html"
        meta_desc = STEP_DESCRIPTIONS.get(num, plain_title)
        json_ld = {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": plain_title,
            "description": meta_desc,
            "inLanguage": "ja",
            "url": canonical,
            "isPartOf": {
                "@type": "Course",
                "name": "Rattle 形式検証 入門ガイド（非公式日本語）",
                "url": f"{BASE_URL}/",
            },
        }
        page_html = render_static_lesson_shell(
            page_title=f"{plain_title}｜Rattle 形式検証 入門ガイド",
            meta_desc=meta_desc,
            canonical_url=canonical,
            json_ld=json_ld,
            active_tab="step",
            active_step=num,
            steps_data=steps_data,
            main_html=main_html,
        )
        write_lf(LESSONS_DIR / f"step0{num}.html", page_html)
        sitemap_urls.append((canonical, "0.9"))

    # Static Glossary page
    glossary_cards = "\n".join(
        f'<article class="glossary-card"><h3>{format_inline_code(e["title"])}</h3>{rewrite_for_lesson_page(e["html"])}</article>'
        for e in glossary_data["entries"]
    )
    glossary_main = f"""
      <section class="hero">
        <h1>📘 Rattle / AnTT 用語集＆記号早見表（英語原語つき）</h1>
        <p class="hero-sub">形式検証・契約・証明義務・AnTT・Rust 固有の用語（全 {len(glossary_data["entries"])} 語）と Unicode 記号の早見表です。リアルタイム検索は <a href="../index.html#glossary">アプリ版</a> で使えます。</p>
      </section>
      {glossary_cards}
      <section class="card" style="margin-top:18px;">
        <h2>🔣 よく出る記号・キーワード早見表</h2>
        {rewrite_for_lesson_page(glossary_data["symbolsHtml"])}
      </section>"""

    glossary_url = f"{BASE_URL}/lessons/glossary.html"
    glossary_desc = "Anthropic の形式検証プログラミング言語 Rattle と証明支援系 AnTT の日本語用語集＆Unicode 記号早見表。契約、証明義務、不変条件、線形型、依存型、パス型などを英語原語つきで解説。"
    glossary_ld = {
        "@context": "https://schema.org",
        "@type": "DefinedTermSet",
        "name": "Rattle / AnTT 形式検証 用語集（非公式日本語）",
        "description": glossary_desc,
        "inLanguage": "ja",
        "url": glossary_url,
    }
    write_lf(
        LESSONS_DIR / "glossary.html",
        render_static_lesson_shell(
            page_title="Rattle / AnTT 用語集＆記号早見表｜Rattle 形式検証 入門ガイド",
            meta_desc=glossary_desc,
            canonical_url=glossary_url,
            json_ld=glossary_ld,
            active_tab="glossary",
            active_step=-1,
            steps_data=steps_data,
            main_html=glossary_main,
        ),
    )
    sitemap_urls.append((glossary_url, "0.8"))

    # sitemap.xml
    lastmod = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    url_nodes = "\n".join(
        f"  <url>\n    <loc>{html.escape(u)}</loc>\n    <lastmod>{lastmod}</lastmod>\n    <priority>{prio}</priority>\n  </url>"
        for u, prio in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_nodes}\n"
        "</urlset>\n"
    )
    write_lf(ROOT / "sitemap.xml", sitemap_xml)

    # robots.txt
    robots_txt = (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {BASE_URL}/sitemap.xml\n"
    )
    write_lf(ROOT / "robots.txt", robots_txt)
    print(f"Built {len(steps_data) + 1} static SEO pages in lessons/, sitemap.xml ({len(sitemap_urls)} URLs), and robots.txt.")


def build() -> None:
    steps_data = []
    for num, rel, short_title, minutes in STEP_FILES:
        md = (ROOT / rel).read_text(encoding="utf-8")
        full_title, body_html = md_to_html(md, strip_h1=True, strip_nav_footer=True)
        steps_data.append({
            "step": num,
            "file": rel,
            "title": full_title,
            "shortTitle": short_title,
            "minutes": minutes,
            "html": body_html,
        })

    exercises_data = []
    for meta in EXERCISE_META:
        ex_path = ROOT / "exercises" / meta["id"]
        sol_path = ROOT / "solutions" / meta["id"]
        exercises_data.append({
            "id": meta["id"],
            "step": meta["step"],
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "ext": ex_path.suffix,
            "starter": ex_path.read_text(encoding="utf-8"),
            "solution": sol_path.read_text(encoding="utf-8"),
            "examples": load_example_files(meta["example_dir"]),
        })

    glossary_data = parse_glossary()

    payload = {
        "steps": steps_data,
        "exercises": exercises_data,
        "glossary": glossary_data,
    }

    SITE_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SITE_DIR / "data.js"
    js = "// Auto-generated by scripts/build_site.py — do not edit manually.\n"
    js += "window.STUDY_RATTLE_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n"
    write_lf(out_path, js)
    print(f"Built {out_path.relative_to(ROOT)} ({len(js):,} bytes): "
          f"{len(steps_data)} steps, {len(exercises_data)} exercise files, "
          f"{len(glossary_data['entries'])} glossary terms.")
    build_seo_artifacts(steps_data, exercises_data, glossary_data)


if __name__ == "__main__":
    build()
