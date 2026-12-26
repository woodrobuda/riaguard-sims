/* Copyright 2026 Roy Woods. First-party validation explorer. No animation, no network. */
/* SPDX-License-Identifier: Apache-2.0 */
(function () {
  "use strict";
  const root = document.getElementById("app");
  const boot = document.getElementById("boot");
  window.__explorerErrors = [];
  window.addEventListener("error", function (event) {
    window.__explorerErrors.push(String(event.message || "error"));
  });

  function b64ToBytes(text) {
    const raw = atob(text);
    const out = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i += 1) out[i] = raw.charCodeAt(i);
    return out;
  }

  async function loadPayload() {
    const bytes = b64ToBytes(boot.textContent.trim());
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const text = await new Response(stream).text();
    return JSON.parse(text);
  }

  function pct(value, digits) {
    if (value === null || value === undefined) return "—";
    return (value * 100).toFixed(digits == null ? 1 : digits) + "%";
  }
  function num(value, digits) {
    if (value === null || value === undefined) return "—";
    return Number(value).toFixed(digits == null ? 2 : digits);
  }

  function table(headers, rows) {
    const head = "<tr>" + headers.map((h) => "<th>" + h + "</th>").join("") + "</tr>";
    const body = rows.map((row) => "<tr>" + row.map((cell) => "<td>" + cell + "</td>").join("") + "</tr>").join("");
    return "<table>" + head + body + "</table>";
  }

  loadPayload().then((payload) => {
    window.__explorer = { payload: payload };
    const emp = payload.example_a.empirical;
    const names = ["spy_bh", "grok", "gemini", "chatgpt", "claude", "five_equal"];
    const costRows = names.map((name) => [
      emp.labels[name],
      pct(emp.cost_sweeps["0.0"][name].holdout.CAGR),
      pct(emp.cost_sweeps["1.0"][name].holdout.CAGR),
      pct(emp.cost_sweeps["2.0"][name].holdout.CAGR),
    ]);
    const holdRows = names.map((name) => {
      const h = emp.cost_sweeps["1.0"][name].holdout;
      return [emp.labels[name], pct(h.CAGR), num(h.Sharpe), num(h.Calmar), pct(h.maxDD)];
    });
    const wf = payload.example_b.empirical.walk_forward;
    const wfRows = [
      ["Sharpe WF, gap 0, selection", pct(wf.sharpe_gap0.selection.CAGR), num(wf.sharpe_gap0.selection.Sharpe), num(wf.sharpe_gap0.selection.Calmar), pct(wf.sharpe_gap0.selection.maxDD)],
      ["Calmar WF, gap 0, selection", pct(wf.calmar_gap0.selection.CAGR), num(wf.calmar_gap0.selection.Sharpe), num(wf.calmar_gap0.selection.Calmar), pct(wf.calmar_gap0.selection.maxDD)],
      ["Sharpe WF, gap 0, holdout", pct(wf.sharpe_gap0.holdout.CAGR), num(wf.sharpe_gap0.holdout.Sharpe), num(wf.sharpe_gap0.holdout.Calmar), pct(wf.sharpe_gap0.holdout.maxDD)],
      ["Calmar WF, gap 0, holdout", pct(wf.calmar_gap0.holdout.CAGR), num(wf.calmar_gap0.holdout.Sharpe), num(wf.calmar_gap0.holdout.Calmar), pct(wf.calmar_gap0.holdout.maxDD)],
      ["Sharpe WF, gap 21, holdout", pct(wf.sharpe_gap21.holdout.CAGR), num(wf.sharpe_gap21.holdout.Sharpe), num(wf.sharpe_gap21.holdout.Calmar), pct(wf.sharpe_gap21.holdout.maxDD)],
      ["Calmar WF, gap 21, holdout", pct(wf.calmar_gap21.holdout.CAGR), num(wf.calmar_gap21.holdout.Sharpe), num(wf.calmar_gap21.holdout.Calmar), pct(wf.calmar_gap21.holdout.maxDD)],
    ];
    const synthA = payload.example_a.synthetic.holdout["1.0"].sleeves;
    const synthRows = payload.example_a.order.map((name) => {
      const row = synthA[name];
      return [payload.example_a.labels[name], pct(row.stats.CAGR), num(row.stats.Sharpe), num(row.stats.Calmar), pct(row.stats.maxDD), num(row.trades_per_year, 1)];
    });
    root.innerHTML = [
      "<p class='disclaimer'><strong>Analysis, not financial advice.</strong> Copyright 2026 Roy Woods. Simulation only. riaguard never places trades.</p>",
      "<h1>riaguard validation examples</h1>",
      "<p>Two presentation examples. Empirical 2010–2026 figures are archived from riaguard PR #5. The live numbers below are a disjoint synthetic holdout scored through the riaguard CLI.</p>",
      "<div class='tabs'><button id='tab-a'>Example A — cost drag</button><button id='tab-b'>Example B — overfitting</button></div>",
      "<section id='panel-a'>",
      "<h2>Example A. Strategy vetting and cost-drag reality check</h2>",
      "<p>High-turnover sleeves can look fine at 0× costs and fail at 1×. The QQQ 3-tranche overlay is shown as a smaller drawdown from sitting in cash, not as extra wealth versus SPY.</p>",
      "<h3>Empirical holdout CAGR at 0× / 1× / 2×</h3>",
      table(["Sleeve", "0×", "1×", "2×"], costRows),
      "<h3>Empirical holdout risk panel, 1× costs</h3>",
      table(["Sleeve", "CAGR", "Sharpe", "Calmar", "Max drop"], holdRows),
      "<h3>Synthetic live holdout, 1× costs</h3>",
      table(["Sleeve", "CAGR", "Sharpe", "Calmar", "Max drop", "Trades / year"], synthRows),
      "<p>Losers stay in the table. Clock, range-break, and dip stand-ins are the high-turnover failures this audit is meant to catch.</p>",
      "</section>",
      "<section id='panel-b' hidden>",
      "<h2>Example B. Catching overfitting before deployment</h2>",
      "<p>Calmar walk-forward improved selection Calmar and then degraded on the disjoint holdout. Selection PBO was 0.56. Neither walk-forward DSR cleared 0.95.</p>",
      table(["Path", "CAGR", "Sharpe", "Calmar", "Max drop"], wfRows),
      "<p>Selection PBO (CSCV): <strong>" + num(payload.example_b.empirical.headline.pbo) + "</strong>. Holdout DSR: Sharpe-WF <strong>" + num(payload.example_b.empirical.dsr.sharpe_gap0) + "</strong>, Calmar-WF <strong>" + num(payload.example_b.empirical.dsr.calmar_gap0) + "</strong>.</p>",
      "<h3>Synthetic live audit</h3>",
      "<p>Selection Sharpe winner: <code>" + payload.example_b.synthetic.sharpe_winner + "</code>. Selection Calmar winner: <code>" + payload.example_b.synthetic.calmar_winner + "</code>. Holdout rank of the Calmar winner: " + payload.example_b.synthetic.calmar_winner_holdout_rank + " of " + payload.example_b.synthetic.n_candidates + ".</p>",
      "<p>Synthetic PBO: " + num(payload.example_b.synthetic.pbo.pbo) + ". Synthetic DSR Sharpe-WF: " + num(payload.example_b.synthetic.dsr.sharpe_gap0) + ". Gate: 0.95.</p>",
      "<ol>",
      "<li>Pre-register rules and costs before looking at holdout.</li>",
      "<li>Causal delay ≥ 1 and walk-forward OOS stitching with switching costs.</li>",
      "<li>Non-zero embargo (gap=21 / purged k-fold).</li>",
      "<li>Cost stress at 2× inside selection.</li>",
      "<li>Gate on DSR, PBO (CSCV), and parameter-neighborhood stability.</li>",
      "</ol>",
      "</section>",
      "<p class='stamp'>Pinned riaguard commit " + payload.riaguard_commit + ". Empirical merge commit " + payload.empirical_merge_commit + ".</p>",
    ].join("");
    const panelA = document.getElementById("panel-a");
    const panelB = document.getElementById("panel-b");
    document.getElementById("tab-a").onclick = function () {
      panelA.hidden = false;
      panelB.hidden = true;
    };
    document.getElementById("tab-b").onclick = function () {
      panelA.hidden = true;
      panelB.hidden = false;
    };
    window.__explorer.ready = true;
  }).catch((err) => {
    window.__explorerErrors.push(String(err));
    root.textContent = "The explorer could not load.";
  });
})();
