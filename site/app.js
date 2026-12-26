(function () {
  "use strict";

  const DATA = window.STUDY_RATTLE_DATA;
  const CHECKER = window.STUDY_RATTLE_CHECKER;
  const STORAGE_KEY = "study_rattle_state_v1";

  const SYMBOLS = [
    { label: "≡", insert: " ≡ " },
    { label: "≤", insert: " ≤ " },
    { label: "×", insert: " × " },
    { label: "⊎", insert: " ⊎ " },
    { label: "→", insert: " → " },
    { label: "ℕ", insert: "ℕ" },
    { label: "λ", insert: "λ " },
    { label: "∷", insert: " ∷ " },
    { label: "requires", insert: "requires {  }" },
    { label: "ensures", insert: "ensures {  }" },
    { label: "#[total]", insert: "#[total]" },
    { label: "prove!", insert: "prove! {  };" },
    { label: ".now", insert: ".now" },
    { label: ".old", insert: ".old" },
    { label: ".new", insert: ".new" },
    { label: "Drop", insert: "#[derive(Drop)]" },
  ];

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        return {
          doneSteps: parsed.doneSteps || {},
          code: parsed.code || {},
          quizAnswers: parsed.quizAnswers || {},
          lastStep: typeof parsed.lastStep === "number" ? parsed.lastStep : 0,
          theme: parsed.theme || null,
        };
      }
    } catch (_) {}
    return { doneSteps: {}, code: {}, quizAnswers: {}, lastStep: 0, theme: null };
  }

  let state = loadState();
  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (_) {}
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  const BASE_PAGE_TITLE = "Rattle 形式検証 入門ガイド（非公式日本語）｜Anthropic Rattle・AnTT を図解＆演習で学ぶ";

  function formatInlineCode(text) {
    return escapeHtml(text).replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  function stripInlineCode(text) {
    return String(text).replace(/`([^`]+)`/g, "$1");
  }

  // Theme handling
  function applyTheme() {
    const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    const active = state.theme || (prefersDark ? "dark" : "light");
    document.documentElement.setAttribute("data-theme", active);
    const btn = document.getElementById("theme-toggle");
    if (btn) btn.textContent = active === "dark" ? "☀️" : "🌙";
  }

  document.getElementById("theme-toggle").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") || "light";
    state.theme = cur === "dark" ? "light" : "dark";
    saveState();
    applyTheme();
  });

  // Compute progress stats
  function getExerciseSummary() {
    let passed = 0;
    let total = 0;
    const perId = {};
    for (const ex of DATA.exercises) {
      const code = state.code[ex.id] !== undefined ? state.code[ex.id] : ex.starter;
      const res = CHECKER.evaluateExercise(ex.id, code, ex.ext);
      passed += res.passed;
      total += res.total;
      perId[ex.id] = res;
    }
    return { passed, total, perId };
  }

  function getQuizSummary() {
    const total = CHECKER.QUIZ_QUESTIONS.length;
    let correct = 0;
    let answered = 0;
    CHECKER.QUIZ_QUESTIONS.forEach((q, idx) => {
      if (state.quizAnswers[idx] !== undefined) {
        answered++;
        if (state.quizAnswers[idx] === q.ans) correct++;
      }
    });
    return { correct, answered, total };
  }

  function updateGlobalProgress() {
    const doneCount = DATA.steps.filter((s) => state.doneSteps[s.step]).length;
    const exSum = getExerciseSummary();
    const quizSum = getQuizSummary();
    const totalUnits = DATA.steps.length + exSum.total + quizSum.total;
    const doneUnits = doneCount + exSum.passed + quizSum.correct;
    const pct = totalUnits ? Math.round((doneUnits / totalUnits) * 100) : 0;

    document.getElementById("overall-pill").textContent = `${pct}%`;
    document.getElementById("top-progress-bar").style.width = `${pct}%`;
    const exBadge = document.getElementById("side-ex-badge");
    if (exBadge) exBadge.textContent = `${exSum.passed}/${exSum.total}`;
    const qBadge = document.getElementById("side-quiz-badge");
    if (qBadge) qBadge.textContent = `${quizSum.correct}/${quizSum.total}`;
    const bnStep = document.getElementById("bn-step-link");
    if (bnStep) bnStep.setAttribute("href", `#step/${state.lastStep}`);
  }

  function renderSidebarSteps(activeStep) {
    const container = document.getElementById("side-steps");
    container.innerHTML = DATA.steps
      .map((s) => {
        const done = !!state.doneSteps[s.step];
        const cls = ["side-step-link", activeStep === s.step ? "active" : ""].join(" ");
        return `<a href="#step/${s.step}" class="${cls}">
          <span>Step ${s.step}：${escapeHtml(s.shortTitle)}</span>
          <span>${done ? "✅" : ""}</span>
        </a>`;
      })
      .join("");
  }

  function setActiveNav(tab, activeStep) {
    document.querySelectorAll("[data-tab]").forEach((el) => {
      el.classList.toggle("active", el.getAttribute("data-tab") === tab);
    });
    renderSidebarSteps(activeStep);
    updateGlobalProgress();
  }

  // Renderers
  function renderHome() {
    setActiveNav("home", -1);
    document.title = BASE_PAGE_TITLE;
    const doneSteps = DATA.steps.filter((s) => state.doneSteps[s.step]).length;
    const exSum = getExerciseSummary();
    const quizSum = getQuizSummary();
    const nextStep = DATA.steps.find((s) => !state.doneSteps[s.step]) || DATA.steps[0];

    const app = document.getElementById("app");
    app.innerHTML = `
      <section class="hero">
        <div class="unofficial-banner">
          <strong>⚠️ 非公式の個人学習用サイト</strong>：Anthropic PBC とは無関係の学習ガイドです。公式 Rattle（<a href="https://github.com/anthropics/rattle" target="_blank" rel="noopener">anthropics/rattle</a>）は研究プレビュー・監査未実施です。
        </div>
        <h1>Rattle 入門ガイド（スマホ＆ブラウザ版）</h1>
        <p class="hero-sub">環境構築なし・PC なしで、Rust 風の形式検証言語 <strong>Rattle</strong> と証明チェッカー <strong>AnTT</strong> を Step 0〜7・図解 15 枚・穴埋め演習・クイズで学べます。</p>
        <div class="cta-row">
          <a href="#step/${nextStep.step}" class="btn btn-primary">📖 Step ${nextStep.step} から読む</a>
          <a href="#quiz" class="btn btn-outline">❓ クイズに挑戦</a>
          <a href="#exercises" class="btn btn-outline">✏️ 演習を開く</a>
        </div>
      </section>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-val">${doneSteps} / ${DATA.steps.length}</div>
          <div class="stat-label">Step 完了</div>
        </div>
        <div class="stat-card">
          <div class="stat-val">${exSum.passed} / ${exSum.total}</div>
          <div class="stat-label">演習クリア</div>
        </div>
        <div class="stat-card">
          <div class="stat-val">${quizSum.correct} / ${quizSum.total}</div>
          <div class="stat-label">クイズ正解</div>
        </div>
      </div>

      <section class="card">
        <h2>🗺️ 学習ステップ（Step 0 〜 Step 7）</h2>
        <div class="step-list">
          ${DATA.steps
            .map((s) => {
              const done = !!state.doneSteps[s.step];
              return `<a href="#step/${s.step}" class="step-item ${done ? "done" : ""}">
                <div class="step-num">${done ? "✓" : `S${s.step}`}</div>
                <div class="step-meta">
                  <div class="step-item-title">${formatInlineCode(s.title)}</div>
                  <div class="step-item-sub">目安 ${escapeHtml(s.minutes)}${done ? " ・ 完了済み" : ""}</div>
                </div>
                <span aria-hidden="true">›</span>
              </a>`;
            })
            .join("")}
        </div>
      </section>

      <section class="card">
        <h2>🔰 最初に押さえる 6 つのキーワード</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>用語（英語）</th><th>意味</th></tr></thead>
            <tbody>
              <tr><td><strong>形式検証</strong><br/><small>Formal Verification</small></td><td>全入力について仕様を満たすことをコンパイル時に数学的証明で検証すること</td></tr>
              <tr><td><strong>契約</strong><br/><small>Contract</small></td><td>関数に付ける事前条件（<code>requires</code>）と事後条件（<code>ensures</code>）の組</td></tr>
              <tr><td><code>requires</code><br/><small>Precondition</small></td><td>関数を<strong>呼び出す側</strong>がコンパイル時に証明すべき前提条件</td></tr>
              <tr><td><code>ensures</code><br/><small>Postcondition</small></td><td>関数が終了時に必ず成り立つことを保証する結果条件</td></tr>
              <tr><td><strong>証明</strong><br/><small>Proof</small></td><td><code>requires</code> から <code>ensures</code> や安全性が導かれることの論理的根拠</td></tr>
              <tr><td><strong>AnTT</strong><br/><small>Proof Assistant</small></td><td>仕様と証明を機械検証する Rattle 付属の証明チェッカー</td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <h2>📊 図解で全体像をつかむ（タップで拡大できます）</h2>
        <figure class="diagram-card">
          <img src="./assets/00-roadmap.svg" alt="学習ロードマップ（Step 0 〜 Step 7）" loading="lazy" class="zoomable-svg" />
          <figcaption class="diagram-caption">図 0：学習ロードマップ（Step 0 〜 Step 7） <span class="zoom-hint">タップで拡大</span></figcaption>
        </figure>
        <figure class="diagram-card">
          <img src="./assets/01-why-rattle.svg" alt="テスト vs 形式検証" loading="lazy" class="zoomable-svg" />
          <figcaption class="diagram-caption">図 1：テスト vs 形式検証 <span class="zoom-hint">タップで拡大</span></figcaption>
        </figure>
        <figure class="diagram-card">
          <img src="./assets/02-architecture.svg" alt="Rattle の検証パイプライン" loading="lazy" class="zoomable-svg" />
          <figcaption class="diagram-caption">図 2：ソースコードから検証済みバイナリまで <span class="zoom-hint">タップで拡大</span></figcaption>
        </figure>
        <figure class="diagram-card">
          <img src="./assets/03-contract-anatomy.svg" alt="契約付き関数の読み方" loading="lazy" class="zoomable-svg" />
          <figcaption class="diagram-caption">図 3：契約付き関数の読み方 <span class="zoom-hint">タップで拡大</span></figcaption>
        </figure>
      </section>

      ${renderFooter()}
    `;
  }

  function renderStep(stepNum) {
    const s = DATA.steps.find((x) => x.step === stepNum) || DATA.steps[0];
    state.lastStep = s.step;
    saveState();
    setActiveNav("step", s.step);
    document.title = `${stripInlineCode(s.title)}｜Rattle 形式検証 入門ガイド`;

    const done = !!state.doneSteps[s.step];
    const stepExercises = DATA.exercises.filter((e) => e.step === s.step);
    const prev = s.step > 0 ? `#step/${s.step - 1}` : "#home";
    const next = s.step < DATA.steps.length - 1 ? `#step/${s.step + 1}` : "#quiz";

    const app = document.getElementById("app");
    app.innerHTML = `
      <div class="step-pills" role="navigation" aria-label="ステップ切替">
        ${DATA.steps
          .map((x) => {
            const cls = ["step-pill", x.step === s.step ? "active" : "", state.doneSteps[x.step] ? "done" : ""].join(" ");
            return `<a href="#step/${x.step}" class="${cls}">S${x.step}${state.doneSteps[x.step] ? " ✓" : ""}</a>`;
          })
          .join("")}
      </div>

      <article class="article">
        <h1>${formatInlineCode(s.title)}</h1>
        ${s.html}

        <div class="step-actions">
          ${
            stepExercises.length
              ? `<a href="#exercise/${stepExercises[0].id}" class="btn btn-primary">✏️ スマホで Step ${s.step} の演習を解く（${stepExercises.length} ファイル）</a>`
              : ""
          }
          <button type="button" id="toggle-step-done" class="btn ${done ? "btn-green" : "btn-outline"}">
            ${done ? "✅ このステップは完了済み（取り消す）" : "☑️ このステップを完了にする"}
          </button>
          <div class="step-nav-row">
            <a href="${prev}" class="btn btn-outline btn-sm">${s.step > 0 ? `← Step ${s.step - 1}` : "← ホーム"}</a>
            <a href="${next}" class="btn btn-outline btn-sm">${s.step < DATA.steps.length - 1 ? `Step ${s.step + 1} →` : "クイズで総仕上げ →"}</a>
          </div>
        </div>
      </article>
      ${renderFooter()}
    `;

    document.getElementById("toggle-step-done").addEventListener("click", () => {
      state.doneSteps[s.step] = !state.doneSteps[s.step];
      saveState();
      renderStep(s.step);
    });
  }

  function renderExercisesList() {
    setActiveNav("exercises", -1);
    const exSum = getExerciseSummary();
    document.title = `穴埋め演習（全 ${exSum.total} 項目）｜Rattle 形式検証 入門ガイド`;

    const app = document.getElementById("app");
    app.innerHTML = `
      <section class="hero">
        <h1>✏️ 穴埋め演習（ブラウザ完結セルフチェック）</h1>
        <p class="hero-sub">Python 不要。スマホのキーボードでも入力しやすい <strong>Unicode 記号 1 タップバー</strong> 付きで、Step 2〜6 の全 30 チェック項目をその場で採点できます（自動保存）。</p>
        <div class="unofficial-banner">
          ※ 本チェッカーは学習用の簡易チェック（<code>scripts/check_exercises.py</code> 相当）です。本物の AnTT 数学証明カーネルではありません。
        </div>
      </section>

      <div class="step-list">
        ${DATA.exercises
          .map((ex) => {
            const r = exSum.perId[ex.id];
            const allOk = r.passed === r.total && r.total > 0;
            return `<a href="#exercise/${ex.id}" class="step-item ${allOk ? "done" : ""}">
              <div class="step-num">${allOk ? "✓" : `${r.passed}/${r.total}`}</div>
              <div class="step-meta">
                <div class="step-item-title">${escapeHtml(ex.title)}</div>
                <div class="step-item-sub">${escapeHtml(ex.subtitle)}</div>
              </div>
              <span aria-hidden="true">›</span>
            </a>`;
          })
          .join("")}
      </div>
      ${renderFooter()}
    `;
  }

  function renderExerciseDetail(exId) {
    setActiveNav("exercises", -1);
    const exIdx = DATA.exercises.findIndex((e) => e.id === exId);
    const ex = DATA.exercises[exIdx >= 0 ? exIdx : 0];
    document.title = `${stripInlineCode(ex.title)}｜穴埋め演習｜Rattle 形式検証 入門ガイド`;
    const currentCode = state.code[ex.id] !== undefined ? state.code[ex.id] : ex.starter;
    const siblingExercises = DATA.exercises.filter((e) => e.step === ex.step);

    const app = document.getElementById("app");
    app.innerHTML = `
      <div style="margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <a href="#exercises" class="btn btn-outline btn-sm">← 演習一覧</a>
        <a href="#step/${ex.step}" class="btn btn-outline btn-sm">📖 Step ${ex.step} 解説を見る</a>
      </div>

      ${
        siblingExercises.length > 1
          ? `<div class="step-pills" role="navigation" aria-label="Step ${ex.step} の演習ファイル切替">
              ${siblingExercises
                .map((sib) => {
                  const fileLabel = sib.id.split("/").slice(1).join("/");
                  const sibCode = state.code[sib.id] !== undefined ? state.code[sib.id] : sib.starter;
                  const sibRes = CHECKER.evaluateExercise(sib.id, sibCode, sib.ext);
                  const sibDone = sibRes.total > 0 && sibRes.passed === sibRes.total;
                  const cls = ["step-pill", sib.id === ex.id ? "active" : "", sibDone ? "done" : ""].join(" ");
                  return `<a href="#exercise/${sib.id}" class="${cls}">${escapeHtml(fileLabel)}${sibDone ? " ✓" : ""}</a>`;
                })
                .join("")}
            </div>`
          : ""
      }

      <section class="card">
        <h2 style="margin-bottom:4px;">${escapeHtml(ex.title)}</h2>
        <p style="margin:0 0 12px;font-size:13px;color:var(--text-muted);">${escapeHtml(ex.subtitle)}</p>

        <div class="ex-tabs" role="tablist">
          <button type="button" class="ex-tab active" data-panel="edit">✏️ 演習エディタ</button>
          <button type="button" class="ex-tab" data-panel="example">📚 参考サンプル</button>
          <button type="button" class="ex-tab" data-panel="solution">💡 解答例</button>
        </div>

        <div id="panel-edit">
          <div style="font-size:11.5px;color:var(--text-muted);margin-bottom:4px;">ワンタップ記号挿入（カーソル位置に入ります）：</div>
          <div class="symbol-bar" id="symbol-bar">
            ${SYMBOLS.map((s, i) => `<button type="button" class="sym-btn" data-sym-idx="${i}">${escapeHtml(s.label)}</button>`).join("")}
          </div>
          <textarea id="code-editor" class="code-editor" spellcheck="false" autocomplete="off" autocorrect="off" autocapitalize="off">${escapeHtml(currentCode)}</textarea>
          <div class="cta-row">
            <button type="button" id="run-check-btn" class="btn btn-primary">✅ セルフチェック実行</button>
            <button type="button" id="reset-code-btn" class="btn btn-outline btn-sm">↺ 初期コードに戻す</button>
          </div>
          <div id="check-output"></div>
        </div>

        <div id="panel-example" hidden>
          ${ex.examples
            .map(
              (f) => `<div class="code-block">
                <div class="code-header"><span class="code-lang">${escapeHtml(f.path)}</span><button type="button" class="copy-btn" data-copy>コピー</button></div>
                <pre><code>${escapeHtml(f.content)}</code></pre>
              </div>`
            )
            .join("")}
        </div>

        <div id="panel-solution" hidden>
          <div class="unofficial-banner">まずは自分で <code>TODO</code> を埋めてから見比べるのがおすすめです！</div>
          <div class="code-block">
            <div class="code-header"><span class="code-lang">solutions/${escapeHtml(ex.id)}</span><button type="button" class="copy-btn" data-copy>コピー</button></div>
            <pre><code>${escapeHtml(ex.solution)}</code></pre>
          </div>
          <button type="button" id="apply-solution-btn" class="btn btn-outline btn-sm">解答例をエディタにコピーしてチェックを試す</button>
        </div>

        <div class="step-nav-row" style="margin-top:16px;">
          ${exIdx > 0 ? `<a href="#exercise/${DATA.exercises[exIdx - 1].id}" class="btn btn-outline btn-sm">← 前の演習</a>` : `<span></span>`}
          ${exIdx < DATA.exercises.length - 1 ? `<a href="#exercise/${DATA.exercises[exIdx + 1].id}" class="btn btn-outline btn-sm">次の演習 →</a>` : `<a href="#quiz" class="btn btn-green btn-sm">クイズへ →</a>`}
        </div>
      </section>
      ${renderFooter()}
    `;

    const editor = document.getElementById("code-editor");
    const output = document.getElementById("check-output");

    function runCheck() {
      const val = editor.value;
      state.code[ex.id] = val;
      saveState();
      const res = CHECKER.evaluateExercise(ex.id, val, ex.ext);
      updateGlobalProgress();

      const allOk = res.passed === res.total;
      output.innerHTML = `
        <div style="margin-top:14px;font-weight:800;font-size:15px;color:${allOk ? "var(--green)" : "var(--text)"};">
          結果：${res.passed} / ${res.total} 項目クリア${allOk ? " 🎉" : ""}
          ${res.todoCount || res.holeCount ? `<span style="font-size:12px;font-weight:500;color:var(--text-muted);margin-left:6px;">(残り TODO: ${res.todoCount}, 穴?: ${res.holeCount})</span>` : ""}
        </div>
        <div class="check-list">
          ${res.results
            .map(
              (r) => `<div class="check-item ${r.ok ? "ok" : "ng"}">
                <div><strong>${r.ok ? "✅" : "⬜"} ${escapeHtml(r.label)}</strong></div>
                ${!r.ok && r.hint ? `<div class="check-hint">💡 ${formatInlineCode(r.hint)}</div>` : ""}
              </div>`
            )
            .join("")}
        </div>
      `;
    }

    editor.addEventListener("input", () => {
      state.code[ex.id] = editor.value;
      saveState();
    });

    document.getElementById("run-check-btn").addEventListener("click", runCheck);

    document.getElementById("reset-code-btn").addEventListener("click", () => {
      if (!confirm("入力中のコードを初期状態に戻しますか？")) return;
      editor.value = ex.starter;
      delete state.code[ex.id];
      saveState();
      runCheck();
    });

    document.getElementById("apply-solution-btn").addEventListener("click", () => {
      editor.value = ex.solution;
      state.code[ex.id] = ex.solution;
      saveState();
      document.querySelector('.ex-tab[data-panel="edit"]').click();
      runCheck();
    });

    // Symbol bar insertion
    document.getElementById("symbol-bar").addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-sym-idx]");
      if (!btn) return;
      const sym = SYMBOLS[Number(btn.getAttribute("data-sym-idx"))];
      const start = editor.selectionStart;
      const end = editor.selectionEnd;
      const val = editor.value;
      editor.value = val.slice(0, start) + sym.insert + val.slice(end);
      const caret = sym.insert.includes("{  }") ? start + sym.insert.indexOf("{  }") + 2 : start + sym.insert.length;
      editor.focus();
      editor.setSelectionRange(caret, caret);
      state.code[ex.id] = editor.value;
      saveState();
    });

    // Tabs
    document.querySelectorAll(".ex-tab").forEach((tabBtn) => {
      tabBtn.addEventListener("click", () => {
        const panel = tabBtn.getAttribute("data-panel");
        document.querySelectorAll(".ex-tab").forEach((b) => b.classList.toggle("active", b === tabBtn));
        ["edit", "example", "solution"].forEach((p) => {
          document.getElementById(`panel-${p}`).hidden = p !== panel;
        });
      });
    });

    // Show initial status cleanly
    runCheck();
  }

  function renderQuiz() {
    setActiveNav("quiz", -1);
    const quizSum = getQuizSummary();
    document.title = `理解度ミニクイズ（全 ${quizSum.total} 問）｜Rattle 形式検証 入門ガイド`;
    const app = document.getElementById("app");
    app.innerHTML = `
      <section class="hero">
        <h1>❓ Step 0〜7 理解度ミニクイズ（全 ${quizSum.total} 問）</h1>
        <p class="hero-sub">タップで回答すると即座に解説が表示されます。スコア：<strong>${quizSum.correct} / ${quizSum.total}</strong>（回答済み ${quizSum.answered} 問）</p>
        ${quizSum.answered > 0 ? `<button type="button" id="reset-quiz-btn" class="btn btn-outline btn-sm">↺ クイズをやり直す</button>` : ""}
      </section>

      ${CHECKER.QUIZ_QUESTIONS.map((q, idx) => {
        const picked = state.quizAnswers[idx];
        const answered = picked !== undefined;
        const isCorrect = picked === q.ans;
        return `<div class="quiz-card">
          <span class="quiz-step-badge">Q${idx + 1} ・ ${escapeHtml(q.step)}</span>
          <p class="quiz-q">${formatInlineCode(q.q)}</p>
          <div class="quiz-choices">
            ${q.choices
              .map((c, ci) => {
                let cls = "quiz-choice";
                if (answered) {
                  if (ci === q.ans) cls += " correct";
                  else if (ci === picked) cls += " wrong";
                }
                return `<button type="button" class="${cls}" data-q="${idx}" data-c="${ci}" ${answered ? "disabled" : ""}>${ci + 1}. ${formatInlineCode(c)}</button>`;
              })
              .join("")}
          </div>
          ${
            answered
              ? `<div class="quiz-exp ${isCorrect ? "" : "wrong"}">
                  <strong>${isCorrect ? "✅ 正解！" : `❌ 不正解（正解は ${q.ans + 1}）`}</strong><br/>
                  ${formatInlineCode(q.exp)}
                </div>`
              : ""
          }
        </div>`;
      }).join("")}
      ${renderFooter()}
    `;

    app.querySelectorAll(".quiz-choice").forEach((btn) => {
      btn.addEventListener("click", () => {
        const qi = Number(btn.getAttribute("data-q"));
        const ci = Number(btn.getAttribute("data-c"));
        state.quizAnswers[qi] = ci;
        saveState();
        renderQuiz();
      });
    });

    const resetBtn = document.getElementById("reset-quiz-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.quizAnswers = {};
        saveState();
        renderQuiz();
      });
    }
  }

  function renderGlossary() {
    setActiveNav("glossary", -1);
    document.title = "Rattle / AnTT 用語集＆記号早見表｜Rattle 形式検証 入門ガイド";
    const app = document.getElementById("app");
    app.innerHTML = `
      <section class="hero">
        <h1>📘 Rattle / AnTT 用語集＆記号早見表</h1>
        <p class="hero-sub">日本語・英語のどちらでもリアルタイム検索できます（全 ${DATA.glossary.entries.length} 語）。</p>
      </section>

      <input id="glossary-search" type="search" class="search-input" placeholder="用語を検索（例：証明義務, invariant, ghost, クレート...）" />
      <div id="glossary-results"></div>

      <section class="card" style="margin-top:18px;">
        <h2>🔣 よく出る記号・キーワード早見表</h2>
        ${DATA.glossary.symbolsHtml}
      </section>
      ${renderFooter()}
    `;

    const input = document.getElementById("glossary-search");
    const list = document.getElementById("glossary-results");

    function updateList() {
      const q = input.value.trim().toLowerCase();
      const matched = q
        ? DATA.glossary.entries.filter((e) => e.search.includes(q))
        : DATA.glossary.entries;
      if (!matched.length) {
        list.innerHTML = `<div class="card">該当する用語が見つかりませんでした。</div>`;
        return;
      }
      list.innerHTML = matched
        .map((e) => `<article class="glossary-card"><h3>${formatInlineCode(e.title)}</h3>${e.html}</article>`)
        .join("");
    }

    input.addEventListener("input", updateList);
    updateList();
  }

  function renderFooter() {
    return `<footer class="site-footer">
      Unofficial study site — <a href="https://github.com/t-keisuke-0/study_rattle" target="_blank" rel="noopener">t-keisuke-0/study_rattle</a> (Apache-2.0) ・
      Upstream: <a href="https://github.com/anthropics/rattle" target="_blank" rel="noopener">anthropics/rattle</a><br />
      <a href="./lessons/step00.html">Step別 静的HTML版</a> ・ <a href="./lessons/glossary.html">用語集（静的版）</a> ・ <a href="./sitemap.xml">Sitemap</a>
    </footer>`;
  }

  // Router
  function route() {
    const hash = (location.hash || "#home").replace(/^#/, "");
    if (hash === "" || hash === "home") {
      renderHome();
    } else if (hash.startsWith("step/")) {
      const n = parseInt(hash.slice(5), 10);
      renderStep(Number.isNaN(n) ? 0 : n);
    } else if (hash === "exercises") {
      renderExercisesList();
    } else if (hash.startsWith("exercise/")) {
      renderExerciseDetail(hash.slice(9));
    } else if (hash === "quiz") {
      renderQuiz();
    } else if (hash === "glossary") {
      renderGlossary();
    } else {
      renderHome();
    }
    try {
      window.scrollTo({ top: 0, behavior: "instant" });
    } catch (_) {
      window.scrollTo(0, 0);
    }
  }

  // Copy button & SVG Lightbox delegation
  const modal = document.getElementById("svg-modal");
  const modalImg = document.getElementById("svg-modal-img");
  const modalTitle = document.getElementById("svg-modal-title");
  let currentZoom = 1.5;

  function applyZoom() {
    const baseW = Math.min(window.innerWidth - 32, 960);
    const w = Math.max(baseW, 640) * currentZoom;
    modalImg.style.width = `${Math.round(w)}px`;
    document.querySelectorAll(".zoom-btn").forEach((b) => {
      b.classList.toggle("active", Number(b.getAttribute("data-zoom-scale")) === currentZoom);
    });
  }

  document.addEventListener("click", (ev) => {
    const copyBtn = ev.target.closest("[data-copy]");
    if (copyBtn) {
      const pre = copyBtn.closest(".code-block")?.querySelector("pre code");
      if (pre && navigator.clipboard) {
        navigator.clipboard.writeText(pre.textContent || "").then(() => {
          copyBtn.textContent = "コピー済み ✓";
          setTimeout(() => (copyBtn.textContent = "コピー"), 1500);
        });
      }
      return;
    }

    const img = ev.target.closest(".zoomable-svg");
    if (img) {
      modalImg.src = img.getAttribute("src");
      modalImg.alt = img.getAttribute("alt") || "";
      modalTitle.textContent = img.getAttribute("alt") || "図解";
      currentZoom = window.innerWidth < 640 ? 1.5 : 1;
      modal.hidden = false;
      document.body.style.overflow = "hidden";
      applyZoom();
      return;
    }

    const zBtn = ev.target.closest(".zoom-btn");
    if (zBtn) {
      currentZoom = Number(zBtn.getAttribute("data-zoom-scale"));
      applyZoom();
    }
  });

  function closeModal() {
    modal.hidden = true;
    document.body.style.overflow = "";
  }
  document.getElementById("svg-modal-close").addEventListener("click", closeModal);
  modal.addEventListener("click", (ev) => {
    if (ev.target === document.getElementById("svg-modal-body")) closeModal();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && !modal.hidden) closeModal();
  });

  window.addEventListener("hashchange", route);
  applyTheme();
  route();
})();
