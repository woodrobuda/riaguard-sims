/* Copyright 2026 Roy Woods. First-party explorer. No animation, no network. */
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

  function money(value) {
    if (value === null || value === undefined) return "—";
    return value.toLocaleString(undefined, { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  }
  function num(value, digits) {
    if (value === null || value === undefined) return "—";
    return Number(value).toLocaleString(undefined, { maximumFractionDigits: digits });
  }
  function pct(value) {
    if (value === null || value === undefined) return "—";
    return (value * 100).toFixed(2) + "%";
  }
  function day(value) {
    return value ? String(value).slice(0, 10) : "—";
  }

  function filterRows(rows, mode) {
    if (mode === "hurt") return rows.filter((row) => row.hurt);
    if (mode === "helped") return rows.filter((row) => row.helped);
    if (mode === "ruin") return rows.filter((row) => row.ruin_base || row.ruin_rule);
    if (mode === "worse_drawdown") return rows.filter((row) => row.worse_drawdown);
    if (mode === "historical") return rows.filter((row) => row.kind === "historical");
    if (mode === "random") return rows.filter((row) => row.kind === "random");
    return rows.slice();
  }

  function sortRows(rows, key, descending) {
    const copy = rows.slice();
    copy.sort((a, b) => {
      if (a[key] < b[key]) return descending ? 1 : -1;
      if (a[key] > b[key]) return descending ? -1 : 1;
      return 0;
    });
    return copy;
  }

  function spread(stats, name) {
    const block = stats[name];
    if (!block) return "—";
    return money(block.median) + " (p10 " + money(block.p10) + ", p90 " + money(block.p90) + ")";
  }

  function rate(stats, name) {
    return (stats[name] * 100).toFixed(1) + "% (" + stats[name.replace("_rate", "")] + " of " + stats.n + ")";
  }

  loadPayload().then((payload) => {
    window.__explorer = { payload: payload, filterRows: filterRows };
    let scenario = "business";
    let mode = "hurt";
    let sortKey = "ending_gap";
    let descending = false;
    let selected = null;
    let view = { lo: 0, hi: 10 };
    let logScale = false;
    const overlays = {
      alerts: true,
      stress: true,
      drawdown: true,
      volatility: false,
      runway: true,
      withdrawal: false,
      inflation: false,
      input: false
    };

    root.innerHTML = [
      "<p class='disclaimer'>Not financial advice. These are educational comparisons on synthetic stand-ins and seeded random paths. The rules were fixed before these results. Nothing here is an order.</p>",
      "<p class='stamp' id='stamp'></p>",
      "<h2>Rule comparison</h2>",
      "<p>Every rule is listed, including the ones that lost. The stress windows are synthetic stand-ins, not a market tape.</p>",
      "<div class='table-wrap'><table id='compare'></table></div>",
      "<div class='controls'><label>Rule <select id='rule-pick'></select></label>",
      "<div class='tabs'><button type='button' data-scenario='business'>Small business</button><button type='button' data-scenario='retiree'>Retiree</button></div></div>",
      "<section id='headlines'></section>",
      "<h2>Where the rule hurt</h2>",
      "<p>This table lists every path for the rule selected above, and it opens on the paths where that rule ended with less wealth than ignoring the alerts. A full timeline is stored for every synthetic stress window, every path where the money ran out, the 40 largest shortfalls, and 8 paths where the rule finished furthest ahead. Other rows still show the ending gap and the worst drop.</p>",
      "<div class='controls'>",
      "<label>Show <select id='mode'>",
      "<option value='hurt' selected>Where the rule hurt</option>",
      "<option value='helped'>Where the rule helped</option>",
      "<option value='ruin'>Money ran out</option>",
      "<option value='worse_drawdown'>Worse worst-drop</option>",
      "<option value='historical'>Historical windows</option>",
      "<option value='all'>All paths</option>",
      "</select></label>",
      "<label>Sort <select id='sort'>",
      "<option value='ending_gap'>Ending gap</option>",
      "<option value='maxdd_base'>Baseline worst drop</option>",
      "<option value='ending_rule'>Rule ending wealth</option>",
      "<option value='alert_count'>Alert count</option>",
      "</select></label>",
      "<label><input id='desc' type='checkbox'> Descending</label>",
      "<span id='row-count'></span>",
      "</div>",
      "<div class='table-wrap'><table><thead><tr><th>Path</th><th>Kind</th><th>Ending gap</th><th>Baseline end</th><th>Rule end</th><th>Baseline drop</th><th>Rule drop</th><th>Ruin</th></tr></thead><tbody id='rows'></tbody></table></div>",
      "<section id='detail' hidden>",
      "<h2 id='detail-title'></h2>",
      "<div class='snap' id='snap'></div>",
      "<div class='controls'>",
      "<label>From <input id='from' type='date'></label>",
      "<label>To <input id='to' type='date'></label>",
      "<button type='button' id='jump-start'>Start</button>",
      "<button type='button' id='jump-middle'>Middle</button>",
      "<button type='button' id='jump-end'>End</button>",
      "<label><input id='log' type='checkbox'> Log wealth scale</label>",
      "</div>",
      "<div class='controls' id='toggles'></div>",
      "<p id='hover'>Move the pointer over the chart. Values for the nearest bar appear here.</p>",
      "<canvas id='wealth' width='1100' height='320'></canvas>",
      "<canvas id='factors' width='1100' height='220'></canvas>",
      "<h3>Why the alerts fired</h3>",
      "<div id='alerts'></div>",
      "</section>",
      "<h2>Ending-gap distribution, all random paths</h2>",
      "<canvas id='hist' width='1100' height='260'></canvas>"
    ].join("");

    const toggleNames = [
      ["alerts", "Alert markers"],
      ["stress", "Stress window"],
      ["drawdown", "Drawdown"],
      ["volatility", "Volatility"],
      ["runway", "Cash runway"],
      ["withdrawal", "Withdrawals"],
      ["inflation", "Inflation"],
      ["input", "Input-cost index"]
    ];
    document.getElementById("toggles").innerHTML = toggleNames.map(function (item) {
      const on = overlays[item[0]] ? " checked" : "";
      return "<label><input type='checkbox' data-overlay='" + item[0] + "'" + on + "> " + item[1] + "</label>";
    }).join("");

    let currentRule = payload.default_rule;

    function pack() {
      return payload.rules[currentRule][scenario];
    }

    function renderCompare() {
      const rows = payload.table[scenario];
      const head = "<tr><th>Rule</th><th>Point</th><th>Helped</th><th>Hurt</th><th>Ending gap median</th><th>p10</th><th>p90</th><th>Worst drop median</th><th>Baseline drop</th><th>Ruin rule</th><th>Moves median</th></tr>";
      const body = rows.map(function (row) {
        return "<tr data-rule='" + row.rule + "'><td>" + row.rule + "</td><td>" + row.point + "</td><td>" + (row.helped_rate * 100).toFixed(1) + "%</td><td>" + (row.hurt_rate * 100).toFixed(1) + "%</td><td>" + money(row.ending_gap.median) + "</td><td>" + money(row.ending_gap.p10) + "</td><td>" + money(row.ending_gap.p90) + "</td><td>" + pct(row.maxdd_rule.median) + "</td><td>" + pct(row.maxdd_base.median) + "</td><td>" + (row.ruin_rule_rate * 100).toFixed(1) + "%</td><td>" + row.moves_median + "</td></tr>";
      }).join("");
      document.getElementById("compare").innerHTML = head + body;
    }

    function headlines() {
      const packNow = pack();
      const stats = packNow.stats_random;
      const hist = packNow.stats_historical;
      document.getElementById("stamp").textContent = "Rule " + currentRule + " selection " + payload.selection_seed + " holdout " + payload.holdout_seed + " freeze " + payload.freeze_commit + " engine " + payload.engine + ". Stress windows are synthetic stand-ins.";
      document.getElementById("headlines").innerHTML = [
        "<h2>Random holdout paths</h2>",
        "<p>Helped (rule ended higher): " + rate(stats, "helped_rate") + ". Hurt (rule ended lower): " + rate(stats, "hurt_rate") + ". Ties: " + stats.tie + ".</p>",
        "<p>Ending gap, rule minus baseline, median " + spread(stats, "ending_gap") + ".</p>",
        "<p>Worst drop, baseline median " + pct(stats.maxdd_base.median) + " (p10 " + pct(stats.maxdd_base.p10) + ", p90 " + pct(stats.maxdd_base.p90) + "). Rule median " + pct(stats.maxdd_rule.median) + " (p10 " + pct(stats.maxdd_rule.p10) + ", p90 " + pct(stats.maxdd_rule.p90) + ").</p>",
        "<p>Milder worst-drop on " + rate(stats, "milder_drawdown_rate") + ". Worse worst-drop on " + rate(stats, "worse_drawdown_rate") + ". Hurt and still a milder drop: " + stats.hurt_and_milder_drawdown + ". Median moves: " + stats.moves_median + ".</p>",
        "<p>Ruin, baseline " + rate(stats, "ruin_base_rate") + ". Ruin, rule " + rate(stats, "ruin_rule_rate") + ".</p>",
        "<h2>Synthetic stress stand-ins</h2>",
        "<p>Helped " + hist.helped + ", hurt " + hist.hurt + ", of " + hist.n + ". These are synthetic stand-ins, not a market tape.</p>"
      ].join("");
      renderCompare();
      drawHist();
    }

    function drawHist() {
      const canvas = document.getElementById("hist");
      const ctx = canvas.getContext("2d");
      const rows = pack().summaries.filter((row) => row.kind === "random");
      const gaps = rows.map((row) => row.ending_gap);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (!gaps.length) return;
      const bins = 40;
      const lo = Math.min.apply(null, gaps);
      const hi = Math.max.apply(null, gaps);
      const span = hi - lo || 1;
      const counts = new Array(bins).fill(0);
      gaps.forEach((gap) => {
        let bin = Math.floor(((gap - lo) / span) * bins);
        if (bin >= bins) bin = bins - 1;
        if (bin < 0) bin = 0;
        counts[bin] += 1;
      });
      const max = Math.max.apply(null, counts);
      const zero = ((0 - lo) / span) * canvas.width;
      counts.forEach((count, i) => {
        const h = (count / max) * (canvas.height - 30);
        ctx.fillStyle = (lo + (i + 0.5) * span / bins) < 0 ? "#9b2226" : "#1d4e4a";
        ctx.fillRect(i * canvas.width / bins + 1, canvas.height - 20 - h, canvas.width / bins - 2, h);
      });
      ctx.strokeStyle = "#222";
      ctx.beginPath();
      ctx.moveTo(zero, 10);
      ctx.lineTo(zero, canvas.height - 20);
      ctx.stroke();
      ctx.fillStyle = "#222";
      ctx.font = "12px sans-serif";
      ctx.fillText("Rule finished lower", 8, 16);
      ctx.fillText("Rule finished higher", canvas.width - 150, 16);
    }

    function renderTable() {
      const rows = sortRows(filterRows(pack().summaries, mode), sortKey, descending);
      const body = document.getElementById("rows");
      body.innerHTML = rows.map((row) => {
        const ruin = (row.ruin_base ? "baseline " : "") + (row.ruin_rule ? "rule" : "");
        return "<tr data-id='" + row.id + "'><td>" + row.id + "</td><td>" + row.kind + " " + row.regime + "</td><td>" + money(row.ending_gap) + "</td><td>" + money(row.ending_base) + "</td><td>" + money(row.ending_rule) + "</td><td>" + pct(row.maxdd_base) + "</td><td>" + pct(row.maxdd_rule) + "</td><td>" + (ruin || "no") + "</td></tr>";
      }).join("");
      document.getElementById("row-count").textContent = rows.length + " paths";
      window.__explorer.visibleIds = rows.map((row) => row.id);
    }

    function timelineOf(id) {
      return pack().timelines[id] || null;
    }

    function setView(lo, hi) {
      const timeline = timelineOf(selected);
      if (!timeline) return;
      const last = timeline.index.length - 1;
      view.lo = Math.max(0, Math.min(lo, last));
      view.hi = Math.max(view.lo, Math.min(hi, last));
      document.getElementById("from").value = timeline.index[view.lo].slice(0, 10);
      document.getElementById("to").value = timeline.index[view.hi].slice(0, 10);
      drawWealth();
      drawFactors();
    }

    function jump(which) {
      const timeline = timelineOf(selected);
      const summary = pack().summaries.find((row) => row.id === selected);
      if (!timeline || !summary) return;
      const bar = which === "start" ? 0 : which === "end" ? timeline.index.length - 1 : summary.middle_bar;
      setView(bar - 20, bar + 20);
    }

    function yOf(value, min, max, height, pad, log) {
      let v = value;
      let a = min;
      let b = max;
      if (log) {
        v = Math.log(Math.max(value, 1));
        a = Math.log(Math.max(min, 1));
        b = Math.log(Math.max(max, 1));
      }
      const t = b === a ? 0.5 : (v - a) / (b - a);
      return height - pad - t * (height - pad * 2);
    }

    function drawWealth() {
      const canvas = document.getElementById("wealth");
      const ctx = canvas.getContext("2d");
      const timeline = timelineOf(selected);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (!timeline) return;
      const lo = view.lo;
      const hi = view.hi;
      const base = timeline.wealth_base.slice(lo, hi + 1);
      const rule = timeline.wealth_rule.slice(lo, hi + 1);
      const min = Math.min.apply(null, base.concat(rule));
      const max = Math.max.apply(null, base.concat(rule));
      if (overlays.stress && timeline.stress_start) {
        const s = timeline.index.findIndex((item) => item.slice(0, 10) === timeline.stress_start.slice(0, 10));
        const e = timeline.index.findIndex((item) => item.slice(0, 10) === timeline.stress_end.slice(0, 10));
        if (e >= lo && s <= hi) {
          const x1 = ((Math.max(s, lo) - lo) / Math.max(hi - lo, 1)) * canvas.width;
          const x2 = ((Math.min(e, hi) - lo) / Math.max(hi - lo, 1)) * canvas.width;
          ctx.fillStyle = "rgba(196,180,154,0.35)";
          ctx.fillRect(x1, 0, x2 - x1, canvas.height);
        }
      }
      function line(series, color) {
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        series.forEach((value, i) => {
          const x = (i / Math.max(series.length - 1, 1)) * canvas.width;
          const y = yOf(value, min, max, canvas.height, 16, logScale);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();
      }
      line(base, "#5c6b73");
      line(rule, "#0b6e4f");
      if (overlays.alerts) {
        timeline.alerts.forEach((alert) => {
          if (alert.bar < lo || alert.bar > hi) return;
          const x = ((alert.bar - lo) / Math.max(hi - lo, 1)) * canvas.width;
          ctx.strokeStyle = alert.crossed === "down" ? "#9b2226" : "#1b4332";
          ctx.beginPath();
          ctx.moveTo(x, 0);
          ctx.lineTo(x, canvas.height);
          ctx.stroke();
        });
      }
    }

    function seriesFor(name, timeline) {
      if (name === "drawdown") return [timeline.drawdown_base, timeline.drawdown_rule];
      if (name === "volatility") return [timeline.volatility];
      if (name === "runway") return [timeline.runway_base, timeline.runway_rule];
      if (name === "withdrawal") return [timeline.withdrawal];
      if (name === "inflation") return [timeline.inflation];
      if (name === "input") return [timeline.input_cost];
      return [];
    }

    function drawFactors() {
      const canvas = document.getElementById("factors");
      const ctx = canvas.getContext("2d");
      const timeline = timelineOf(selected);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (!timeline) return;
      const names = ["drawdown", "volatility", "runway", "withdrawal", "inflation", "input"].filter((name) => overlays[name]);
      const colors = ["#9b2226", "#5c6b73", "#0b6e4f", "#005f73", "#bb3e03", "#6a4c93", "#ca6702"];
      let colorIndex = 0;
      names.forEach((name) => {
        seriesFor(name, timeline).forEach((series) => {
          if (!series) return;
          const slice = series.slice(view.lo, view.hi + 1).map((value) => (value === null ? null : value));
          const finite = slice.filter((value) => value !== null);
          if (!finite.length) return;
          const min = Math.min.apply(null, finite);
          const max = Math.max.apply(null, finite);
          ctx.strokeStyle = colors[colorIndex % colors.length];
          colorIndex += 1;
          ctx.beginPath();
          let started = false;
          slice.forEach((value, i) => {
            if (value === null) return;
            const x = (i / Math.max(slice.length - 1, 1)) * canvas.width;
            const y = yOf(value, min, max, canvas.height, 12, false);
            if (!started) { ctx.moveTo(x, y); started = true; }
            else ctx.lineTo(x, y);
          });
          ctx.stroke();
        });
      });
      ctx.fillStyle = "#333";
      ctx.font = "12px sans-serif";
      ctx.fillText(names.length ? names.join(", ") : "Toggle a factor to draw it", 8, 16);
    }

    function showDetail(id) {
      selected = id;
      const summary = pack().summaries.find((row) => row.id === id);
      const timeline = timelineOf(id);
      const detail = document.getElementById("detail");
      detail.hidden = false;
      document.getElementById("detail-title").textContent = summary.scenario + " " + id + (summary.hurt ? " — rule hurt" : summary.helped ? " — rule helped" : " — tie");
      if (!timeline) {
        document.getElementById("snap").textContent = "Full timeline was not stored for this path. Ending gap " + money(summary.ending_gap) + ". Worst drop baseline " + pct(summary.maxdd_base) + ", rule " + pct(summary.maxdd_rule) + ".";
        document.getElementById("alerts").textContent = "";
        return;
      }
      const cells = [
        ["", "Start", "Middle", "End"],
        ["Date", day(timeline.index[0]), day(summary.middle_date), day(timeline.index[timeline.index.length - 1])],
        ["Baseline value", money(summary.wealth_start_base), money(summary.wealth_middle_base), money(summary.ending_base)],
        ["Rule value", money(summary.wealth_start_rule), money(summary.wealth_middle_rule), money(summary.ending_rule)],
        ["Baseline runway (months)", num(summary.runway_start_base, 1), num(summary.runway_middle_base, 1), num(summary.runway_end_base, 1)],
        ["Rule runway (months)", num(summary.runway_start_rule, 1), num(summary.runway_middle_rule, 1), num(summary.runway_end_rule, 1)],
        ["Worst drop so far, baseline", pct(timeline.drawdown_base[0]), pct(summary.maxdd_to_middle_base), pct(summary.maxdd_base)],
        ["Worst drop so far, rule", pct(timeline.drawdown_rule[0]), pct(summary.maxdd_to_middle_rule), pct(summary.maxdd_rule)],
        ["Ruin", "no", (summary.ruin_base || summary.ruin_rule) ? "see end" : "no", (summary.ruin_base ? "baseline " : "") + (summary.ruin_rule ? "rule" : "") || "no"]
      ];
      document.getElementById("snap").innerHTML = "<table>" + cells.map((line) => "<tr>" + line.map((cell) => "<td>" + cell + "</td>").join("") + "</tr>").join("") + "</table>";
      document.getElementById("alerts").innerHTML = timeline.alerts.length ? timeline.alerts.map((alert) => {
        const features = Object.keys(alert.features).map((key) => key + "=" + alert.features[key]).join(", ");
        return "<p>" + day(alert.ts) + " " + alert.crossed + " from " + alert.from + " to " + alert.to + ". score=" + alert.score + " threshold=" + alert.threshold + ". " + features + "</p>";
      }).join("") : "<p>No direction-change alert on this path. The mix never moved.</p>";
      setView(0, timeline.index.length - 1);
    }

    function hover(event) {
      const timeline = timelineOf(selected);
      if (!timeline) return;
      const canvas = document.getElementById("wealth");
      const rect = canvas.getBoundingClientRect();
      const x = (event.clientX - rect.left) * (canvas.width / rect.width);
      const span = Math.max(view.hi - view.lo, 1);
      let bar = view.lo + Math.round((x / canvas.width) * span);
      if (bar < view.lo) bar = view.lo;
      if (bar > view.hi) bar = view.hi;
      const vol = timeline.volatility[bar];
      const input = timeline.input_cost ? timeline.input_cost[bar] : null;
      document.getElementById("hover").textContent = [
        day(timeline.index[bar]),
        "baseline " + money(timeline.wealth_base[bar]),
        "rule " + money(timeline.wealth_rule[bar]),
        "baseline drop " + pct(timeline.drawdown_base[bar]),
        "rule drop " + pct(timeline.drawdown_rule[bar]),
        "baseline runway " + num(timeline.runway_base[bar], 2) + " months",
        "rule runway " + num(timeline.runway_rule[bar], 2) + " months",
        "vol " + (vol === null ? "—" : pct(vol)),
        "withdrawal " + money(timeline.withdrawal[bar]),
        "inflation index " + num(timeline.inflation[bar], 4),
        "input cost " + (input === null || input === undefined ? "—" : num(input, 2))
      ].join(" · ");
    }

    document.getElementById("wealth").addEventListener("mousemove", hover);
    document.getElementById("wealth").addEventListener("wheel", function (event) {
      event.preventDefault();
      const timeline = timelineOf(selected);
      if (!timeline) return;
      const span = view.hi - view.lo;
      const next = event.deltaY < 0 ? Math.max(5, Math.floor(span * 0.8)) : Math.min(timeline.index.length - 1, Math.ceil(span * 1.25));
      const mid = (view.lo + view.hi) / 2;
      setView(Math.round(mid - next / 2), Math.round(mid + next / 2));
    }, { passive: false });
    let drag = null;
    document.getElementById("wealth").addEventListener("pointerdown", function (event) {
      drag = { x: event.clientX, lo: view.lo, hi: view.hi };
    });
    window.addEventListener("pointerup", function () { drag = null; });
    window.addEventListener("pointermove", function (event) {
      if (!drag || !selected) return;
      const timeline = timelineOf(selected);
      const canvas = document.getElementById("wealth");
      const dx = event.clientX - drag.x;
      const bars = Math.round((-dx / canvas.getBoundingClientRect().width) * (drag.hi - drag.lo));
      const span = drag.hi - drag.lo;
      let lo = drag.lo + bars;
      let hi = lo + span;
      if (lo < 0) { hi -= lo; lo = 0; }
      if (hi > timeline.index.length - 1) { lo -= hi - (timeline.index.length - 1); hi = timeline.index.length - 1; }
      setView(lo, hi);
    });

    document.getElementById("rows").addEventListener("click", function (event) {
      const row = event.target.closest("tr");
      if (row) showDetail(row.getAttribute("data-id"));
    });
    document.getElementById("mode").addEventListener("change", function (event) {
      mode = event.target.value;
      renderTable();
    });
    document.getElementById("sort").addEventListener("change", function (event) {
      sortKey = event.target.value;
      renderTable();
    });
    document.getElementById("desc").addEventListener("change", function (event) {
      descending = event.target.checked;
      renderTable();
    });
    document.getElementById("log").addEventListener("change", function (event) {
      logScale = event.target.checked;
      drawWealth();
    });
    document.getElementById("from").addEventListener("change", function () { applyDates(); });
    document.getElementById("to").addEventListener("change", function () { applyDates(); });
    function applyDates() {
      const timeline = timelineOf(selected);
      if (!timeline) return;
      const from = document.getElementById("from").value;
      const to = document.getElementById("to").value;
      let lo = 0;
      let hi = timeline.index.length - 1;
      timeline.index.forEach((item, i) => {
        const d = item.slice(0, 10);
        if (from && d < from) lo = i + 1;
        if (to && d <= to) hi = i;
      });
      setView(lo, hi);
    }
    document.getElementById("jump-start").addEventListener("click", function () { jump("start"); });
    document.getElementById("jump-middle").addEventListener("click", function () { jump("middle"); });
    document.getElementById("jump-end").addEventListener("click", function () { jump("end"); });
    document.getElementById("toggles").addEventListener("change", function (event) {
      const name = event.target.getAttribute("data-overlay");
      if (!name) return;
      overlays[name] = event.target.checked;
      drawWealth();
      drawFactors();
    });
    root.querySelector(".tabs").addEventListener("click", function (event) {
      const name = event.target.getAttribute("data-scenario");
      if (!name) return;
      scenario = name;
      selected = null;
      document.getElementById("detail").hidden = true;
      headlines();
      renderTable();
    });

    const rulePick = document.getElementById("rule-pick");
    rulePick.innerHTML = payload.rule_order.map(function (ruleId) {
      return "<option value='" + ruleId + "'" + (ruleId === currentRule ? " selected" : "") + ">" + ruleId + "</option>";
    }).join("");
    rulePick.addEventListener("change", function (event) {
      currentRule = event.target.value;
      selected = null;
      document.getElementById("detail").hidden = true;
      mode = "hurt";
      document.getElementById("mode").value = "hurt";
      headlines();
      renderTable();
    });
    document.getElementById("compare").addEventListener("click", function (event) {
      const row = event.target.closest("tr");
      if (!row || !row.getAttribute("data-rule")) return;
      currentRule = row.getAttribute("data-rule");
      rulePick.value = currentRule;
      selected = null;
      document.getElementById("detail").hidden = true;
      mode = "hurt";
      document.getElementById("mode").value = "hurt";
      headlines();
      renderTable();
    });

    headlines();
    renderTable();
    const hurtRows = filterRows(pack().summaries, "hurt");
    const withLine = hurtRows.filter(function (row) { return pack().timelines[row.id]; });
    const firstHurt = withLine[0] || hurtRows[0];
    if (firstHurt) showDetail(firstHurt.id);
  }).catch((error) => {
    window.__explorerErrors.push(String(error));
    root.textContent = "The report data did not open: " + error;
  });
})();
