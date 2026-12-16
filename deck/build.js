// Build deck/ASX_Risk_Foundation_v1.pptx from deck/data.json (numbers) and deck/img (fan charts).
// Run: node deck/build.js   (after `uv run python deck/build_data.py`)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const html2pptx = require("./html2pptx");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));
const DIR = path.join(__dirname, "slides");
fs.mkdirSync(DIR, { recursive: true });

const C = { ink: "14213D", slate: "3D4A5C", teal: "1F8A8A", coral: "E4572E", amber: "F2A541", paper: "F5F3EE",
            muted: "7B8794", line: "D9D4C7", white: "FFFFFF", tealSoft: "DDEFEF", coralSoft: "FBE3DC" };
const pct = (v, d = 0) => (v == null ? "–" : `${(100 * v).toFixed(d)}%`);
const f2 = (v) => (v == null ? "–" : v.toFixed(2));
const S = D.summary, M = S.model, SC = S.scorecard, LV = S.leverage_rank;
const EXP = D.exploratory, RC = EXP.recalibration;
const boot = Object.fromEntries(EXP.bootstrap.map((b) => [b.b, b]));
const TOTAL = 27;

const CSS = `html{background:#fff}body{width:720pt;height:405pt;margin:0;padding:0;position:relative;display:flex;
font-family:Arial,Helvetica,sans-serif;color:#${C.ink};background:#${C.paper}}
p,li{margin:0;font-size:11pt;line-height:1.35}ul{margin:0;padding-left:14pt}li{margin-bottom:4pt}
.abs{position:absolute}.kick{font-size:9pt;letter-spacing:1.5pt;color:#${C.teal};font-weight:bold}
h1{margin:0;font-family:Georgia,serif;font-weight:normal;font-size:20pt;color:#${C.ink};line-height:1.15}
.foot{font-size:7.5pt;color:#${C.muted}}.small{font-size:9pt;color:#${C.slate}}.num{font-family:Georgia,serif}
.card{background:#fff;border:1px solid #${C.line};border-radius:6pt}.placeholder{background:#e9e6de}`;

function page({ n, kicker, title, body, dark = false }) {
  const bg = dark ? `background:#${C.ink};` : "";
  const head = title ? `
<p class="abs kick" style="left:36pt;top:22pt;width:640pt;${dark ? "color:#" + C.amber : ""}">${kicker || ""}</p>
<h1 class="abs" style="left:36pt;top:36pt;width:648pt;${dark ? "color:#fff" : ""}">${title}</h1>
<div class="abs" style="left:36pt;top:66pt;width:48pt;height:3pt;background:#${C.coral}"></div>` : "";
  const foot = n ? `
<p class="abs foot" style="left:36pt;top:384pt;width:400pt;${dark ? "color:#9AA5B1" : ""}">ASX Risk Foundation Model · v1 results and v2 proposal</p>
<p class="abs foot" style="left:604pt;top:384pt;width:80pt;text-align:right;${dark ? "color:#9AA5B1" : ""}">${n} / ${TOTAL}</p>` : "";
  return `<!DOCTYPE html><html><head><style>${CSS}</style></head><body style="${bg}">${head}${body}${foot}</body></html>`;
}

const p = (x, y, w, html, style = "") => `<p class="abs" style="left:${x}pt;top:${y}pt;width:${w}pt;${style}">${html}</p>`;
const ul = (x, y, w, items, style = "") =>
  `<ul class="abs" style="left:${x}pt;top:${y}pt;width:${w}pt;${style}">${items.map((i) => `<li>${i}</li>`).join("")}</ul>`;
const box = (x, y, w, h, style = "") => `<div class="abs" style="left:${x}pt;top:${y}pt;width:${w}pt;height:${h}pt;${style}"></div>`;
const ph = (id, x, y, w, h) => `<div id="${id}" class="abs placeholder" style="left:${x}pt;top:${y}pt;width:${w}pt;height:${h}pt"></div>`;
const kpi = (x, y, w, label, value, sub, color = C.ink) =>
  box(x, y, w, 78, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(x + 12, y + 10, w - 24, label, "font-size:9pt;color:#" + C.slate) +
  p(x + 12, y + 26, w - 24, value, `font-family:Georgia,serif;font-size:24pt;color:#${color}`) +
  p(x + 12, y + 58, w - 24, sub, "font-size:8.5pt;color:#" + C.muted);

// ---------------------------------------------------------------------------------------------------------------
const slides = [];
const add = (html, after, notes) => slides.push({ html, after, notes });

const TH = (t) => ({ text: t, options: { bold: true, color: C.white, fill: { color: C.ink }, fontSize: 9 } });
const tbl = (rows, ph, rel, fs = 9) => (slide) =>
  slide.addTable(rows, { x: ph.x, y: ph.y, w: ph.w, colW: rel.map((c) => (ph.w * c) / rel.reduce((a, b) => a + b, 0)), fontSize: fs, fontFace: "Arial", color: C.ink,
                          border: { type: "solid", pt: 0.5, color: C.line }, fill: { color: C.white }, valign: "middle",
                          margin: 0.04 });

// 1 Title
add(page({ dark: true, body:
  p(36, 70, 560, "ASX RISK FOUNDATION MODEL", `font-size:10pt;letter-spacing:3pt;color:#${C.amber};font-weight:bold`) +
  `<h1 class="abs" style="left:36pt;top:92pt;width:600pt;color:#fff;font-size:34pt">A generative model of company fundamentals for forward credit-stress risk</h1>` +
  box(36, 214, 60, 4, `background:#${C.coral}`) +
  p(36, 232, 560, "v1 results across the ASX 200, how it works, and the proposal for v2", "font-size:14pt;color:#DCE3EA") +
  p(36, 330, 560, "For decision: sign-off to proceed to v2 · Data to 17 December 2026", "font-size:10pt;color:#9AA5B1") }),
  null, "Purpose: get sign-off for v2. Structure: why, how it works step by step, how it behaved historically, three stock examples, what v2 looks like, and the decision.");

// 2 Bottom line
add(page({ n: 2, kicker: "THE BOTTOM LINE", title: "Best ranking of all benchmarks, but probabilities run too high", body:
  kpi(36, 92, 152, "Ranking accuracy (AUC)", f2(M.auc), `scorecard ${f2(SC.auc)} · leverage ${f2(LV.auc)}`, C.teal) +
  kpi(200, 92, 152, "Average predicted vs actual", `${pct(M.mean_predicted)} / ${pct(D.meta.base_rate)}`, "2-year stress rate", C.coral) +
  kpi(364, 92, 152, "Forecast ranges hold", `${pct(D.coverage80)}`, `in 80% range (${pct(D.coverage95)} in 95%)`, C.teal) +
  kpi(528, 92, 156, "Cost to build the history", D.ops["Extraction cost (all reports, estimated)"].split(" ")[0], "one laptop, no cloud", C.ink) +
  box(36, 186, 648, 1, `background:#${C.line}`) +
  p(36, 198, 310, "<b>What v1 shows</b>", `font-size:12pt;color:#${C.teal}`) +
  ul(36, 218, 310, [
    `Walk-forward FY2012–FY2023: ${M.n.toLocaleString()} company-years, ${M.onsets} stress onsets, each year scored only with data published by then.`,
    `Clearly ahead of leverage, Altman Z'' and own-history methods; level with a logistic scorecard (gap +${boot.scorecard_2y.diff.toFixed(3)}, not yet proven).`,
    `Pre-registered test: <b>does not pass</b> — Brier ${M.brier.toFixed(3)} vs ${D.meta.base_brier.toFixed(3)} for guessing the average.`]) +
  p(374, 198, 310, "<b>Why proceed anyway</b>", `font-size:12pt;color:#${C.coral}`) +
  ul(374, 218, 310, [
    `The overprediction is fixable: recalibrating on earlier years only cuts the Brier score to ${RC.brier_recal.toFixed(3)}, below the base rate (${RC.base_brier.toFixed(3)}) and the scorecard (${RC.brier_scorecard.toFixed(3)}).`,
    "The gaps are specific: lender tests by sector, half-yearly data, survivorship, calibration.",
    "The pipeline is cheap and runs end to end: ~US$18 per reporting season to refresh."]) }),
  null, "Lead with the honest result: strongest ranking, but fails the calibration test we set ourselves before seeing results. The ask is to fund v2 to fix the specific gaps.");

// 3 Why
add(page({ n: 3, kicker: "WHY WE BUILT IT", title: "A forward view of lender trouble, from fundamentals alone", body:
  ul(36, 100, 300, [
    "<b>Forward-looking:</b> today's ratios say where a company is; we need where it could be in 1–2 years.",
    "<b>Fundamentals only:</b> no share prices, so it is an independent check on the market.",
    "<b>Explainable:</b> every score traces back to filings and to a named lender test.",
    "<b>Portfolio-ready:</b> joint scenarios across companies, not 200 separate numbers.",
    "<b>Cheap to run:</b> refresh each reporting season on one machine."]) +
  box(364, 100, 320, 250, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(380, 112, 290, "<b>What existing measures miss</b>", `font-size:12pt;color:#${C.ink}`) +
  ul(380, 136, 290, [
    "<b>Leverage snapshots</b> (net debt/EBITDA) are backward-looking and ignore how volatile earnings are.",
    "<b>Scorecards</b> (Altman-style, logistic) give a number, not the paths that lead there.",
    "<b>Market-implied measures</b> need prices and move with sentiment.",
    "A <b>generative</b> model writes plausible futures for each company, so the risk is the share of futures that breach a lender test."],
    "font-size:10.5pt") }),
  null, "Set up the problem in terms the team cares about: early warning on credit stress, independent of the market.");

// 4 Section
const section = (n, num, title, sub) => add(page({ n, dark: true, body:
  p(36, 120, 120, num, `font-family:Georgia,serif;font-size:64pt;color:#${C.amber}`) +
  `<h1 class="abs" style="left:36pt;top:210pt;width:600pt;color:#fff;font-size:30pt">${title}</h1>` +
  p(36, 260, 600, sub, "font-size:13pt;color:#DCE3EA") }), null, sub);
section(4, "01", "The method, step by step", "From annual reports to a probability of covenant-level stress");

// 5 Method on a page
const steps = [
  ["1", "Read the filings", "Every ASX 200 annual report since FY2008; a language model extracts ~50 line items, each cited to its page"],
  ["2", "Write each year as a sentence", "24 ratios + 8 events + macro backdrop become 44 tokens per company-year"],
  ["3", "Learn the grammar", `A 5.2M-parameter transformer learns how years follow each other: US filings first, then ASX`],
  ["4", "Write futures", "500 possible next-two-year paths per company under historical macro scenarios"],
  ["5", "Apply lender tests", "Coded covenant tests on every path; probability = share of paths that breach"]];
add(page({ n: 5, kicker: "THE METHOD ON ONE PAGE", title: "Five steps from filings to a forward stress probability", body:
  steps.map(([k, t, d], i) => {
    const x = 36 + i * 132;
    return box(x, 104, 120, 200, `background:#fff;border:1px solid #${C.line};border-top:4pt solid #${i < 2 ? C.slate : i < 4 ? C.teal : C.coral};border-radius:4pt`) +
      p(x + 10, 116, 100, k, `font-family:Georgia,serif;font-size:26pt;color:#${i < 2 ? C.slate : i < 4 ? C.teal : C.coral}`) +
      p(x + 10, 156, 100, `<b>${t}</b>`, "font-size:11pt") + p(x + 10, 190, 100, d, "font-size:9pt;color:#" + C.slate);
  }).join("") +
  p(36, 320, 648, "Steps 1, 2 and 5 are coded and auditable. Only steps 3–4 are learned. The model never sees a company name, a share price or the answer: at each backtest date it is retrained only on data published before that date.",
    `font-size:10.5pt;color:#${C.ink}`) }),
  null, "Walk the five boxes left to right. Emphasise that risk logic (step 5) is coded, not learned, so every score is explainable as 'x% of plausible futures breach test y'.");

// 6 Data
const cov = D.coverage;
add(page({ n: 6, kicker: "STEP 1 · DATA", title: "Every number is read from an annual report and cited to its page", body:
  ul(36, 100, 300, [
    "Reports downloaded from ASX announcements, including under old company codes and for companies that later failed.",
    "A language model reads only the statement and note pages and returns each figure with its page.",
    "Code checks every report: the balance sheet balances, profit reconciles, the figure appears on the cited page, units are consistent.",
    "Failures are re-read by a stronger model; values that still fail are dropped, never guessed.",
    "Distress events come from ASX headlines (administrations, covenant waivers, raises) and going-concern notes in the reports."],
    "font-size:10.5pt") + ph("t6", 356, 100, 328, 250) }),
  (s, P) => tbl([[TH("Data"), TH("v1")],
    ["Universe", "200 ASX 200 + 25 past failures"],
    ["Annual reports found", cov["Annual reports found / expected"]],
    ["Reports read by language model", cov["Reports extracted by language model"]],
    ["Values extracted (current year)", cov["Extracted values (current year, after dropping failed checks)"]],
    ["Random audit: confirmed on the page", cov["Random audit: values confirmed by independent re-read of cited page"]],
    ["Manual audit (development)", cov["Hand-audited values correct (development sample)"]],
    ["Distress events (admin / covenant / going concern)", cov["Distress events (administration / covenant / going concern)"]],
    ["US pretraining data (SEC filings)", cov["US SEC pretraining data"]],
    ["Extraction cost", D.ops["Extraction cost (all reports, estimated)"]]], P.t6, [1.85, 2.7], 8.5)(s),
  "The data is the expensive, slow part of any model like this. We automated it: about 9 cents per report, with page-level citations and audits.");

// 7 Sentence
const ef = D.example_frame, ev = ef.values;
const tokSel = ef.tokens.filter((t) => /^(group|size|m:gdp|m:policy|f:rev_growth|f:ebitda_margin|f:interest_cover|f:nd_ebitda|f:gearing|f:equity_assets|e:administration|e:capital_raise)/.test(t));
add(page({ n: 7, kicker: "STEP 2 · REPRESENTATION", title: "Each company-year becomes a 44-token 'sentence' the model can read", body:
  p(36, 98, 300, `<b>Example: BlueScope Steel, FY2012</b> (the steel downturn)`, "font-size:11pt") +
  ph("t7", 36, 120, 300, 170) +
  p(36, 300, 300, "Ratios, not dollars, so a A$1bn and a US$100bn company share one vocabulary. Missing values get their own token instead of being filled in.",
    "font-size:9.5pt;color:#" + C.slate) +
  box(356, 98, 328, 252, `background:#${C.ink};border-radius:6pt`) +
  p(370, 108, 300, "<b>The same year as tokens (selection)</b>", "font-size:10pt;color:#" + C.amber) +
  p(370, 128, 300, tokSel.map((t) => t.replace(/</g, "&lt;")).join("<br>"), "font-family:'Courier New',monospace;font-size:9pt;color:#E8EDF2;line-height:1.45") +
  p(370, 310, 300, `Each value is placed in one of 64 bins learned from the data (b0 = lowest); the full vocabulary is ${ef.vocab.toLocaleString()} tokens.`,
    "font-size:8.5pt;color:#9AA5B1") }),
  (s, P) => tbl([[TH("Ratio"), TH("FY2012")],
    ["Revenue growth", pct(ev.rev_growth, 1)], ["EBITDA margin", pct(ev.ebitda_margin, 1)],
    ["Interest cover", `${f2(ev.interest_cover)}x`], ["Net debt / EBITDA", ev.nd_ebitda == null ? "n/a (EBITDA < 0)" : f2(ev.nd_ebitda)],
    ["Gearing (net debt / assets)", pct(ev.gearing, 1)], ["Equity / assets", pct(ev.equity_assets, 1)],
    ["Operating cash flow / revenue", pct(ev.cfo_rev, 1)]], P.t7, [1.9, 2.25], 9)(s),
  "This is the key idea: by turning a year of accounts into a sentence, a language-model architecture can learn how company finances evolve, the way a text model learns grammar.");

// 8 Learning
add(page({ n: 8, kicker: "STEP 3 · LEARNING", title: "Learn from 11,000 US companies, then specialise on the ASX", body:
  box(36, 100, 200, 200, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(48, 110, 180, "<b>Pretrain</b>", `font-size:13pt;color:#${C.slate}`) +
  p(48, 134, 180, `US SEC filings: ${D.coverage["US SEC pretraining data"]} (${D.n_pretrain_frames.toLocaleString()} frames). ASX dual listings excluded so nothing leaks into the test.`, "font-size:10pt") +
  p(48, 236, 180, `~${Math.round(D.timings.pretrain / 60)} min per checkpoint on a laptop`, "font-size:9pt;color:#" + C.muted) +
  box(260, 100, 200, 200, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(272, 110, 180, "<b>Fine-tune</b>", `font-size:13pt;color:#${C.teal}`) +
  p(272, 134, 180, `ASX annual reports: ${D.coverage["Company-years with model frames (ASX)"]}. Adds ASX-specific patterns and the distress events.`, "font-size:10pt") +
  p(272, 236, 180, `~${Math.round(D.timings.finetune)} seconds per refresh`, "font-size:9pt;color:#" + C.muted) +
  box(484, 100, 200, 200, `background:#${C.tealSoft};border-radius:6pt`) +
  p(496, 110, 180, "<b>No look-ahead</b>", `font-size:13pt;color:#${C.ink}`) +
  p(496, 134, 180, "For each backtest year we pretrain and fine-tune only on filings published before that date (5 pretraining checkpoints, 12 fine-tunes). Each value carries its publication date.", "font-size:10pt") +
  p(36, 318, 648, "Model: decoder-only transformer, 5.2 million parameters, trained by next-token prediction (the same objective as chat models, at about 1/100,000th of the size).",
    "font-size:10pt;color:#" + C.slate) }),
  null, "Why pretrain on the US: ASX data alone (~3,300 company-years) is too small to learn from. US filings teach general dynamics; fine-tuning adapts them to the ASX.");

// 9 Futures
add(page({ n: 9, kicker: "STEP 4 · WRITING FUTURES", title: "For each company the model writes 500 possible next two years", body:
  p(36, 98, 420, `<b>Example: Paladin Energy today</b> — spread of the 500 sampled paths`, "font-size:11pt") +
  `<img class="abs" src="${path.join(__dirname, "img/fan_PDN.png")}" style="left:36pt;top:118pt;width:430pt;height:161pt">` +
  ul(486, 104, 198, [
    "Each path is a plausible sequence of next year's accounts, given the company's history.",
    "Each path is paired with a historical macro scenario (growth, rates, AUD, commodity prices). The same scenario is used across all companies, so path <i>i</i> is one consistent state of the world.",
    "That makes the output a joint scenario matrix a portfolio optimiser can use."], "font-size:9.5pt") +
  p(36, 300, 430, `Paladin's interest cover is ${f2(D.stocks.high.interest_cover[D.stocks.high.fy.indexOf(D.stocks.high.now.fy)])}x on its FY${String(D.stocks.high.now.fy).slice(2)} accounts. The median path recovers above the 1.5x test, but a large share of paths stays below it, so the model gives ${pct(D.stocks.high.now.p2y)} over two years.`,
    "font-size:10pt") }),
  null, "This is what 'generative' means here: the model does not output a score directly; it writes futures, and we count how many end in trouble.");

// 10 Engine
add(page({ n: 10, kicker: "STEP 5 · LENDER TESTS", title: "Coded covenant tests turn paths into a probability", body:
  ph("t10", 36, 100, 400, 210) +
  box(456, 100, 228, 210, `background:#${C.coralSoft};border-radius:6pt`) +
  p(470, 112, 200, "<b>Outputs per company</b>", "font-size:12pt") +
  ul(470, 136, 204, [
    "<b>P(stress) within 1 and 2 years</b> = share of the 500 paths that breach any test.",
    "<b>Distance to distress</b> = median path's headroom to the nearest test, in units of the spread of paths.",
    "<b>Main rule</b> = which test drives the risk (cover, leverage, losses…)."], "font-size:9.5pt") +
  p(36, 322, 648, "The same tests label what actually happened historically, so the model is scored on exactly what it predicts. Three test refinements were made before any results were seen (logged in the spec): net-cash companies are not 'stressed' by weak earnings; write-downs are added back as lenders do; REIT interest cover was dropped because reported REIT earnings include property revaluations.",
    "font-size:9pt;color:#" + C.slate) }),
  (s, P) => tbl([[TH("Company type"), TH("A year counts as stressed if…")],
    ["Industrials, resources, services", "Net debt / EBITDA > 4.0x, or EBITDA ≤ 0 or interest cover < 1.5x while holding net debt"],
    ["REITs", "Gearing (net debt / assets) > 45%"],
    ["Banks, insurers, diversified financials", "A net loss, or equity / assets falls > 25% in a year"],
    ["All companies", "Administration, receivership or creditor scheme; covenant waiver; going-concern warning (non-financials)"]],
    P.t10, [1.55, 2.6], 9)(s),
  "The tests are deliberately simple and generic in v1. That is also the biggest weakness, see the infrastructure point later.");

// 11 Testing
add(page({ n: 11, kicker: "HOW WE TESTED IT", title: "A walk-forward backtest with the pass mark fixed before seeing results", body:
  D.per_origin.years.map((y, i) => {
    const x = 36 + i * 30;
    return box(x, 104, 26, 80, `background:#fff;border:1px solid #${C.line};border-radius:3pt`) +
      p(x, 108, 26, "FY" + String(y).slice(2), "font-size:7.5pt;text-align:center;font-weight:bold") +
      p(x, 128, 26, String(D.per_origin.n[i]), "font-size:8pt;text-align:center;color:#" + C.slate) +
      p(x, 152, 26, String(D.per_origin.onsets[i]), "font-size:8pt;text-align:center;color:#" + C.coral);
  }).join("") +
  p(36, 190, 360, `Per origin year: companies at risk (grey) and those that became stressed within 2 years (red). Retrain → score → wait two years → compare.`,
    "font-size:8.5pt;color:#" + C.muted) +
  ul(36, 258, 360, [
    "12 origin years, FY2012–FY2023. At each, retrain on data published by 30 April of the next year, then score every company.",
    "Outcome: did a company not already stressed become stressed within 2 years?",
    `${M.n.toLocaleString()} company-years at risk, ${M.onsets} onsets (${pct(D.meta.base_rate, 1)}).`], "font-size:9.5pt") +
  box(416, 98, 268, 252, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(430, 108, 240, "<b>Pre-registered pass rule (SPEC §7)</b>", "font-size:11pt") +
  ul(430, 130, 244, [
    "Ranks better than leverage alone (AUC)",
    "Probability error (Brier) below guessing the average rate",
    "Forecast ranges within ±10 points of nominal"], "font-size:9.5pt") +
  p(430, 204, 240, "<b>Benchmarks, built the same way</b>", "font-size:11pt") +
  ul(430, 226, 244, [
    "Leverage rank (net debt / EBITDA)",
    "Logistic accounting scorecard, refit each year",
    "Altman Z'' (book version)",
    "Own-history resampling (our earlier structural approach)"], "font-size:9.5pt") }),
  null,
  "Pre-registration matters: we fixed the rule and the benchmarks before running the model on outcomes, so the result cannot be tuned after the fact.");

// 12 Section
section(12, "02", "How it behaved historically", "FY2012–FY2023, scored point in time against four benchmarks");

// 13 Headline results
const order = [["model", "Foundation model"], ["scorecard", "Accounting scorecard"], ["altman_z2", "Altman Z''"],
               ["structural_lite", "Own-history resampling"], ["leverage_rank", "Leverage rank"]];
add(page({ n: 13, kicker: "RESULTS · RANKING", title: "Best ranking of risky companies of all five methods", body:
  ph("c13", 36, 96, 380, 250) +
  box(436, 96, 248, 250, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(450, 106, 224, "<b>Is the lead real?</b> (bootstrap over companies)", "font-size:11pt") +
  ul(450, 126, 226, EXP.bootstrap.map((b) => {
    const nm = { scorecard_2y: "Scorecard", leverage_rank: "Leverage", altman_z2: "Altman Z''", structural_lite_2y: "Own history" }[b.b];
    return `vs ${nm}: <b>+${b.diff.toFixed(3)}</b> (95% range ${b.ci95[0] >= 0 ? "+" : ""}${b.ci95[0].toFixed(3)} to +${b.ci95[1].toFixed(3)})`;
  }), "font-size:9.5pt") +
  p(450, 284, 224, `Clear lead over three benchmarks. Against the scorecard the model is ahead in ${pct(boot.scorecard_2y.share_positive)} of resamples, so the lead is not yet established.`,
    "font-size:9.5pt;color:#" + C.slate) }),
  (s, P) => s.addChart("bar", [{ name: "AUC", labels: order.map((o) => o[1]), values: order.map((o) => S[o[0]].auc) }], {
    ...P.c13, barDir: "bar", chartColors: [C.teal, C.amber, C.amber, C.amber, C.amber], valAxisMinVal: 0.5, valAxisMaxVal: 0.75,
    valAxisMajorUnit: 0.05, showValue: true, dataLabelFormatCode: "0.000", dataLabelFontSize: 9, catAxisLabelFontSize: 9,
    valAxisLabelFontSize: 8, showTitle: true, title: "AUC, 2-year stress onset (0.5 = coin flip)", titleFontSize: 10,
    catAxisOrientation: "maxMin", valGridLine: { color: "E5E1D8", size: 0.5 }, showLegend: false }),
  "AUC: the chance a company that became stressed was scored higher than one that didn't. 0.69 vs 0.56 for leverage alone.");

// 14 Through time
add(page({ n: 14, kicker: "RESULTS · THROUGH TIME", title: "The lead holds in most years, but the model does not time the cycle", body:
  ph("c14", 36, 96, 430, 250) +
  ul(486, 104, 198, [
    `Model ahead of the scorecard in ${D.auc_by_origin.model.filter((v, i) => v > D.auc_by_origin.scorecard[i]).length} of 12 years; behind in the early years with the least training data.`,
    "Strongest in FY2017–FY2021, including the COVID period.",
    "Its <b>average</b> predicted stress does not track how many companies actually became stressed each year — its value is ranking companies at a point in time, not forecasting the cycle."],
    "font-size:9.5pt") }),
  (s, P) => s.addChart("line", [
    { name: "Foundation model", labels: D.auc_by_origin.years.map((y) => "FY" + String(y).slice(2)), values: D.auc_by_origin.model },
    { name: "Scorecard", labels: D.auc_by_origin.years.map((y) => "FY" + String(y).slice(2)), values: D.auc_by_origin.scorecard },
    { name: "Leverage rank", labels: D.auc_by_origin.years.map((y) => "FY" + String(y).slice(2)), values: D.auc_by_origin.leverage }], {
    ...P.c14, chartColors: [C.teal, C.amber, "9AA5B1"], lineSize: 2, lineDataSymbolSize: 5, valAxisMinVal: 0.4, valAxisMaxVal: 0.9,
    valAxisMajorUnit: 0.1, showLegend: true, legendPos: "b", legendFontSize: 9, catAxisLabelFontSize: 8, valAxisLabelFontSize: 8,
    showTitle: true, title: "AUC by origin year", titleFontSize: 10, valGridLine: { color: "E5E1D8", size: 0.5 } }),
  "Be upfront: this is a ranking tool. It tells you who is most exposed, not how bad next year will be overall.");

// 15 Calibration
add(page({ n: 15, kicker: "RESULTS · CALIBRATION", title: "Probabilities run too high at the top end — and this is fixable", body:
  ph("c15", 36, 96, 400, 250) +
  box(456, 96, 228, 250, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(470, 106, 204, "<b>What went wrong</b>", "font-size:11pt;color:#" + C.coral) +
  p(470, 126, 204, `Riskiest tenth: predicted ${pct(D.calibration.predicted[9])}, actual ${pct(D.calibration.realised[9])}. The rest are close. Overall ${pct(M.mean_predicted)} predicted vs ${pct(D.meta.base_rate)} actual, so Brier ${M.brier.toFixed(3)} misses the ${D.meta.base_brier.toFixed(3)} pass mark.`, "font-size:9.5pt") +
  p(470, 210, 204, "<b>Fix tested (after the fact)</b>", "font-size:11pt;color:#" + C.teal) +
  p(470, 230, 204, `Rescale probabilities each year using only earlier years' outcomes: Brier ${RC.brier_recal.toFixed(3)} vs ${RC.base_brier.toFixed(3)} base rate and ${RC.brier_scorecard.toFixed(3)} scorecard (FY${String(RC.origins[0]).slice(2)}–FY${String(RC.origins.at(-1)).slice(2)}). Exploratory: v2 must re-earn it under a fresh pre-registered test.`, "font-size:9.5pt") }),
  (s, P) => s.addChart("bar", [
    { name: "Predicted", labels: D.calibration.decile.map((d) => "D" + d), values: D.calibration.predicted },
    { name: "Actual", labels: D.calibration.decile.map((d) => "D" + d), values: D.calibration.realised }], {
    ...P.c15, barGrouping: "clustered", chartColors: [C.teal, C.coral], valAxisMinVal: 0, valAxisMaxVal: 0.6, valAxisMajorUnit: 0.1,
    valAxisLabelFormatCode: "0%", showLegend: true, legendPos: "b", legendFontSize: 9, catAxisLabelFontSize: 8,
    valAxisLabelFontSize: 8, showTitle: true, title: "2-year stress: predicted vs actual, by decile of model score", titleFontSize: 10,
    valGridLine: { color: "E5E1D8", size: 0.5 } }),
  "Calibration is a known, cheap fix for generative models; the ranking is the hard part and that worked.");

// 16 Failures
const caseRows = EXP.cases.filter((c) => c.scored.length);
const pickCases = ["TEN", "BLY", "VAH", "PDN", "DSH", "RCR", "EHL"];
const SHORT = { TEN: "Ten Network", BLY: "Boart Longyear", VAH: "Virgin Australia", PDN: "Paladin Energy", DSH: "Dick Smith",
                RCR: "RCR Tomlinson", EHL: "Emeco" };
add(page({ n: 16, kicker: "RESULTS · REAL FAILURES", title: "Real failures: strong on stretched balance sheets, weak on sudden collapses", body:
  ph("t16", 36, 96, 648, 200) +
  p(36, 306, 648, `${caseRows.length} of ${EXP.cases.length} verified administrations / lender-driven recapitalisations fall inside the test window. ${caseRows.filter((c) => c.scored.some((x) => x.in_breach)).length} were already in breach of a lender test on their accounts (B), so simple metrics flagged them too. The misses (Dick Smith, RCR Tomlinson) failed through write-downs and contract losses that annual ratios did not show beforehand.`,
    "font-size:9.5pt;color:#" + C.slate) }),
  (s, P) => tbl([[TH("Company"), TH("Event"), TH("Last score before event"), TH("Earlier")],
    ...pickCases.map((t) => caseRows.find((c) => c.ticker === t)).filter(Boolean).map((c) => {
      const sc = [...c.scored].reverse();
      const f = (x) => `FY${String(x.origin).slice(2)}: ${pct(x.p2y)} · rank ${x.rank}/${x.n}${x.in_breach ? " · B" : ""}`;
      return [`${SHORT[c.ticker]} (${c.ticker})`,
              `${c.event_date.slice(0, 7)} ${c.event_type}`, f(sc[0]), sc.slice(1).map(f).join("\n")];
    })], P.t16, [1.6, 1.3, 2.0, 2.1], 8.5)(s),
  "Ten Network was ranked 2nd of 154 three years before administration. Be honest about Dick Smith and RCR: those are the cases v2 needs half-year data and more signals for.");

// 17 Section
section(17, "03", "Three stocks: how the score behaves", "High end, low end and the most volatile score in the universe");

// Stock slides
function stockSlide(n, role, kicker, title, bullets, notes) {
  const st = D.stocks[role];
  add(page({ n, kicker, title, body:
    ph("c", 36, 96, 400, 200) +
    ph("t", 36, 304, 400, 66) +
    box(456, 96, 228, 274, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
    p(470, 106, 204, `<b>${st.name} (${st.ticker})</b>`, "font-size:11pt") +
    p(470, 124, 204, `Today: <b>${pct(st.now.p2y)}</b> over 2 years · ${pct(st.now.p1y)} over 1 year`, `font-size:9.5pt;color:#${C.teal}`) +
    ul(470, 146, 206, bullets, "font-size:8.5pt;line-height:1.25") }),
    (s, P) => {
      const labels = st.origins.map((y) => "FY" + String(y).slice(2));
      s.addChart("line", [
        { name: "Foundation model P(stress 2y)", labels, values: st.p2y },
        { name: "Accounting scorecard", labels, values: st.scorecard }], {
        ...P.c, chartColors: [C.teal, C.amber], lineSize: 2, lineDataSymbolSize: 6, valAxisMinVal: 0, valAxisMaxVal: 1,
        valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0%", showLegend: true, legendPos: "b", legendFontSize: 8,
        catAxisLabelFontSize: 8, valAxisLabelFontSize: 8, valGridLine: { color: "E5E1D8", size: 0.5 } });
      const idx = st.fy.map((y, i) => [y, i]).filter(([y]) => st.origins.includes(y) || y === st.now.fy);
      const keep = idx.filter((_, k) => k % 2 === 0 || k === idx.length - 1);
      const row = (lab, arr, fmt) => [lab, ...keep.map(([, i]) => fmt(arr[i]))];
      const fx = (v) => (v == null ? "–" : v >= 100 ? "net cash" : `${v.toFixed(1)}x`);
      tbl([[TH("FY"), ...keep.map(([y]) => TH(String(y)))],
        row("EBITDA margin", st.ebitda_margin, (v) => pct(v)),
        row("Interest cover", st.interest_cover, fx),
        row("Net debt / EBITDA", st.nd_ebitda, (v) => (v == null ? "–" : `${v.toFixed(1)}x`))], P.t, [1.6, ...keep.map(() => 1)], 8)(s);
    }, notes);
}
const H = D.stocks.high, L = D.stocks.low, V = D.stocks.volatile;
const lastCover = (st) => st.interest_cover[st.fy.indexOf(st.now.fy)];
const rk = (st, y) => { const i = st.origins.indexOf(y); return `${st.rank[i]}/${st.n[i]}`; };
stockSlide(18, "high", "HIGH END", "Paladin Energy: flagged years ahead of its 2017 administration", [
  `Model rank ${rk(H, 2014)} (FY14), ${rk(H, 2015)} (FY15), ${rk(H, 2016)} (FY16); scorecard only ${pct(H.scorecard[3])}–${pct(H.scorecard[4])} in FY15–16.`,
  "Uranium downturn: negative EBITDA and cover, repeated equity raises 2009–14.",
  "Administrators July 2017; creditors approved a deed of company arrangement in December.",
  `Today: Langer Heinrich restart, net cash, but cover ${f2(lastCover(H))}x, so ${pct(H.now.p2y)}.`,
  "Caveat: already in breach most years, so leverage metrics flagged it too."],
  "This is the model working as intended on a real failure. Point out the gap between the model and the scorecard in FY2015–17.");
stockSlide(19, "low", "LOW END", "TechnologyOne: consistently in the safest tenth, with no false alarms", [
  `Score ${pct(Math.min(...L.p2y))}–${pct(Math.max(...L.p2y))} every year; rank ${rk(L, 2022)} in FY22.`,
  "Net cash throughout; EBITDA margin up from ~20% to ~47%; no meaningful interest cost.",
  "No administrations, waivers, going-concern notes, raises or suspensions; no stress outcomes.",
  `Today: ${pct(L.now.p2y)}. The model does not invent risk where the accounts show none.`,
  "Scorecard agrees (5–8%); the model's edge is at the other end of the list."],
  "The low end matters for confidence: a model that cried wolf on quality compounders would not be usable.");
stockSlide(20, "volatile", "MOST VOLATILE SCORE", "BlueScope: the score follows the steel cycle — and why that is right", [
  `FY12: margin ${pct(V.ebitda_margin[V.fy.indexOf(2012)])}, cover ${f2(V.interest_cover[V.fy.indexOf(2012)])}x → ${pct(V.p2y[0])} (rank ${rk(V, 2012)}). Equity raised 2008–09 and 2011.`,
  `FY15: cover ${f2(V.interest_cover[V.fy.indexOf(2015)])}x → ${pct(V.p2y[3])}. FY16: margin ${pct(V.ebitda_margin[V.fy.indexOf(2016)])}, cover ${f2(V.interest_cover[V.fy.indexOf(2016)])}x → ${pct(V.p2y[4])}.`,
  `Net cash from FY18. FY20 rose to ${pct(V.p2y[8])} under COVID-era scenarios, then fell back.`,
  `Today: ${pct(V.now.p2y)}. Scorecard stayed at 9–18%, missing both the danger and the recovery.`,
  "The swings are signal: they track real moves in earnings and debt."],
  "Use this to explain how the model works: same company, the score moves with the balance sheet and the macro backdrop. The scorecard barely moves.");

// 21 Today
add(page({ n: 21, kicker: "TODAY", title: `${D.today.n} companies scored on data to 17 December 2026`, body:
  ph("t21", 36, 96, 420, 260) +
  box(476, 96, 208, 260, `background:#fff;border:1px solid #${C.line};border-radius:6pt`) +
  p(490, 106, 184, `<b>${D.today.n_breach} already at covenant-level stress</b>`, "font-size:11pt;color:#" + C.coral) +
  p(490, 128, 184, `Mostly leveraged infrastructure (e.g. ${D.today.breach_names.slice(0, 5).join(", ")}): lenders accept more debt there than our generic 4.0x test, so these are partly a v1 label limitation.`, "font-size:9.5pt") +
  p(490, 220, 184, "<b>How to read the list</b>", "font-size:11pt;color:#" + C.teal) +
  p(490, 242, 184, "Companies not yet in breach, ranked by 2-year stress probability. Use the ranking; the levels are too high until calibration is added in v2.", "font-size:9.5pt") }),
  (s, P) => tbl([[TH("Ticker"), TH("Company"), TH("P 2y"), TH("P 1y"), TH("ND/EBITDA"), TH("Cover"), TH("Main test")],
    ...D.today.watch.map((w) => [w.ticker, w.name.replace(/ Limited\.?| Ltd\.?/i, ""), pct(w.p2y), pct(w.p1y),
      w.nd == null ? "–" : `${w.nd.toFixed(1)}x`, w.cover == null ? "–" : `${w.cover.toFixed(1)}x`,
      { cover_low: "interest cover", nd_ebitda_high: "leverage", loss: "loss", equity_drop: "capital fall",
        ev_administration: "event", ev_going_concern: "event", ebitda_nonpositive: "EBITDA ≤ 0" }[w.rule] || w.rule])],
    P.t21, [0.5, 1.75, 0.45, 0.45, 0.65, 0.5, 0.95], 8.5)(s),
  "Watchlist, not verdicts. Each name links back to filings and the test driving it.");

// 22 Running it
add(page({ n: 22, kicker: "OPERATING IT", title: "Runs on one laptop for about US$18 a reporting season", body:
  ph("t22", 36, 96, 400, 200) +
  ul(456, 100, 228, [
    "Refresh after each reporting season (Feb–Mar, Aug–Sep): download, extract, fine-tune, rescore.",
    "Pretraining on US data refreshed once a year.",
    "A retrained model only replaces the current one if it is no worse on the frozen backtest (promotion gate).",
    "Everything is versioned in git; every score is reproducible from the repo."], "font-size:9.5pt") }),
  (s, P) => tbl([[TH("Task"), TH("Cost / time")],
    ["Extract full history (3,089 reports)", D.ops["Extraction cost (all reports, estimated)"]],
    ["Extract a reporting season (~200 reports)", D.ops["Extraction cost per reporting season (~200 new reports)"]],
    ["Pretrain on SEC data (per checkpoint)", D.ops["SEC pretraining per checkpoint (local)"]],
    ["Fine-tune on ASX", D.ops["ASX fine-tune per cutoff"]],
    ["Score 200 companies × 500 paths × 2 years", D.ops["Scoring ~200 companies × 500 paths × 2 years"]],
    ["Hardware", D.ops["Hardware"]]], P.t22, [2.5, 3.0], 9)(s),
  "Operationally this is light. The cost is people time on data quality and governance, not compute.");

// 23 Limitations
add(page({ n: 23, kicker: "LIMITATIONS", title: "What v1 cannot yet claim", body:
  ul(36, 100, 310, [
    "<b>Generic lender tests.</b> One 4.0x leverage test over-flags infrastructure and utilities.",
    "<b>Few true failures.</b> 15 verified failures in the test window; most outcomes are covenant-level stress, not default.",
    "<b>Calibration.</b> Raw probabilities run high; the fix is exploratory.",
    "<b>Lead over a simple scorecard is not yet proven.</b>"], "font-size:10.5pt") +
  ul(366, 100, 318, [
    "<b>Survivorship.</b> Today's ASX 200 plus known failures; past members that left quietly are missing (175 company-years lost to old codes).",
    "<b>Annual statutory data only.</b> No half-years, no underlying earnings, no debt maturity profile.",
    "<b>Licensing.</b> ASX terms require written authority for commercial use of announcement PDFs.",
    "<b>Extraction errors exist</b> (~4% of audited values); checks catch most, not all."], "font-size:10.5pt") }),
  null, "Owning the limitations is what makes the v2 ask credible.");

// 24 Section
section(24, "04", "What v2 looks like", "Make it decision-grade: right labels, more data, calibrated, wired into the portfolio");

// 25 v2 workstreams
const ws = [
  ["Labels that match lending", C.coral, ["Sector-specific covenant tests (infrastructure, utilities, REITs on funds from operations)", "Debt maturity ladder and refinancing wall from the notes", "External labels: rating actions, defaults"]],
  ["More and better data", C.slate, ["Half-yearly reports (≈2× the data, half the lag)", "Historical ASX 200 membership to remove survivorship", "Underlying earnings, facilities, revaluations; ASX data licence"]],
  ["Calibrated model", C.teal, ["Walk-forward calibration layer in production", "Explicit macro stress scenarios (rates +3%, recession, commodity shock)", "Richer events from filings text (guidance cuts, auditor changes)"]],
  ["Portfolio integration", C.amber, ["Joint scenario matrix into the optimiser (limit on simultaneous stress)", "Monthly watchlist with the test and filings behind each name", "Alerts when a score crosses a band"]]];
add(page({ n: 25, kicker: "V2 · SCOPE", title: "Four workstreams, each closing a gap v1 exposed", body:
  ws.map(([t, col, items], i) => {
    const x = 36 + i * 164;
    return box(x, 98, 152, 252, `background:#fff;border:1px solid #${C.line};border-top:4pt solid #${col};border-radius:4pt`) +
      p(x + 10, 108, 132, `<b>${t}</b>`, "font-size:11pt") + ul(x + 10, 140, 136, items, "font-size:9pt");
  }).join("") }),
  null, "Each workstream maps to a limitation on the previous slide. Labels and data first, because they change what the model learns.");

// 26 v2 plan and gates
add(page({ n: 26, kicker: "V2 · PLAN AND SUCCESS CRITERIA", title: "Three phases, each with a gate; the test is fixed before we start", body:
  [["A", "Labels and data", "Sector covenants, maturities, half-years, historical membership, external labels", "Gate: v1 model rescored on new labels; data audit ≥ 95%"],
   ["B", "Model and calibration", "Retrain on half-years; calibration layer; macro stress scenarios", "Gate: pre-registered v2 test (right)"],
   ["C", "Pilot in the portfolio", "Scenario matrix in the optimiser; monthly watchlist; run alongside current process", "Gate: one reporting season live; independent model validation"]]
    .map(([k, t, d, g], i) => {
      const y = 98 + i * 86;
      return box(36, y, 380, 76, `background:#fff;border:1px solid #${C.line};border-left:5pt solid #${[C.slate, C.teal, C.amber][i]};border-radius:4pt`) +
        p(50, y + 8, 30, k, `font-family:Georgia,serif;font-size:22pt;color:#${[C.slate, C.teal, C.amber][i]}`) +
        p(84, y + 8, 320, `<b>${t}</b>`, "font-size:11pt") + p(84, y + 26, 320, d, "font-size:9pt;color:#" + C.slate) +
        p(84, y + 52, 320, g, `font-size:9pt;color:#${C.ink};font-weight:bold`);
    }).join("") +
  box(436, 98, 248, 248, `background:#${C.ink};border-radius:6pt`) +
  p(450, 108, 224, "<b>v2 passes only if, out of sample:</b>", "font-size:11pt;color:#" + C.amber) +
  ul(450, 132, 212, [
    "Brier below both the base rate and the scorecard",
    "AUC ahead of the scorecard with a bootstrap range above zero",
    "Forecast ranges within ±5 points of nominal",
    "Most non-breached failures in the top fifth a year before",
    "Infrastructure false alarms halved vs v1"], "font-size:9.5pt;color:#E8EDF2") +
  p(450, 300, 224, `Estimated data cost for half-years: ≈ ${D.ops["Extraction cost (all reports, estimated)"].split(" ")[0]} one-off (similar report count); compute stays on one laptop.`, "font-size:8.5pt;color:#9AA5B1") }),
  null, "Same discipline as v1: success criteria written down before any results. That is what lets us trust the outcome either way.");

// 27 Decision
add(page({ n: 27, kicker: "DECISION REQUESTED", title: "Sign-off to proceed to v2", body:
  ul(36, 104, 400, [
    "<b>Approve the v2 scope</b> (four workstreams) and the phased plan with gates.",
    "<b>Approve the pre-registered v2 success criteria</b> as the bar for production use.",
    "<b>Start the ASX data licence request</b> for commercial use of announcement documents.",
    "<b>Nominate an independent validator</b> for phase C.",
    "<b>Agree the pilot portfolio</b> and the owner for the monthly watchlist."], "font-size:12pt") +
  box(456, 104, 228, 220, `background:#${C.tealSoft};border-radius:6pt`) +
  p(470, 116, 204, "<b>Why now</b>", "font-size:12pt") +
  ul(470, 140, 206, [
    "The hard parts are built: data pipeline, model, backtest harness.",
    "v1 shows a real ranking signal on ASX data.",
    "The remaining gaps are specific and cheap to close.",
    "Running cost is negligible; the investment is analyst time."], "font-size:10pt") }),
  null, "Close on the ask. Everything in the deck is reproducible from the repo; report.html has the full detail.");

// ---------------------------------------------------------------------------------------------------------------
(async () => {
  const pptx = new pptxgen();
  pptx.layout = "LAYOUT_16x9";
  pptx.author = "ASX Risk Foundation";
  pptx.title = "ASX Risk Foundation Model — v1 results and v2 proposal";
  for (const [i, sl] of slides.entries()) {
    const f = path.join(DIR, `s${String(i + 1).padStart(2, "0")}.html`);
    fs.writeFileSync(f, sl.html);
    const { slide, placeholders } = await html2pptx(f, pptx);
    const P = Object.fromEntries(placeholders.map((q) => [q.id, q]));
    if (sl.after) sl.after(slide, P);
    if (sl.notes) slide.addNotes(sl.notes);
  }
  const out = path.join(__dirname, "ASX_Risk_Foundation_v1.pptx");
  await pptx.writeFile({ fileName: out });
  console.log(out, slides.length, "slides");
})().catch((e) => { console.error(e); process.exit(1); });
