// Interval charts drawn from data.figures (every value is a claims.json display value). Colours come from CSS classes,
// so light and dark themes share one drawing.
interface V { claim: string; i: number; value: string }
// ends: a range with no centre (the paper's smallest and largest value), drawn as a dotted span between two hollow points
// bar: a plain count drawn from 0, with its value written past the end (descriptive counts, no interval)
interface Row { label: string; mean: number; lo?: number; hi?: number; hollow?: boolean; span?: boolean; ends?: boolean; bar?: string; tip: string }

const NS = "http://www.w3.org/2000/svg";
const num = (v: V): number => parseFloat(v.value.replace(/,/g, ""));

function svg(tag: string, attrs: Record<string, string | number>, text?: string): SVGElement {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  if (text !== undefined) n.textContent = text;
  return n;
}

type Opts = { min: number; max: number; ticks: number[]; unit: string; rowH?: number; rowHn?: number; band?: [number, number, string]; line?: [number, string]; zeroNote?: string };

// each chart draws in its own task, so the page's 11 charts never make one long task while the page loads
function draw(host: HTMLElement, rows: Row[], o: Opts): void {
  setTimeout(() => drawNow(host, rows, o), 0);
}

function drawNow(host: HTMLElement, rows: Row[], o: Opts): void {
  // drawn at the column's own pixel width, so labels and ticks keep their 13 to 14px on a phone instead of scaling down
  const W = Math.max(300, Math.round(host.clientWidth || 600)), narrow = W < 480;
  const left = narrow ? 176 : 196, right = narrow ? 12 : 24, top = 28;
  const rowH = narrow ? (o.rowHn ?? Math.max(34, Math.round((o.rowH ?? 44) * 0.62))) : (o.rowH ?? 44), H = top + rows.length * rowH + 40;
  const x = (v: number) => left + ((v - o.min) / (o.max - o.min)) * (W - left - right);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": host.closest("figure")?.querySelector(".chart__title")?.textContent ?? "" });
  if (o.band) {
    root.append(svg("rect", { x: x(o.band[0]), y: top - 8, width: x(o.band[1]) - x(o.band[0]), height: rows.length * rowH + 8, class: "ch-band" }));
    root.append(svg("text", { x: x(o.band[1]) - 4, y: top - 12, "text-anchor": "end", class: "ch-note" }, o.band[2]));
  }
  for (const t of o.ticks) {
    root.append(svg("line", { x1: x(t), x2: x(t), y1: top - 8, y2: top + rows.length * rowH, class: t === 0 ? "ch-zero" : "ch-grid" }));
    root.append(svg("text", { x: x(t), y: top + rows.length * rowH + 22, "text-anchor": "middle", class: "ch-tick" }, `${t}${o.unit}`));
  }
  if (o.zeroNote) {
    // a note naming what the zero line means (the floor), above the plot beside the line, like the chance-line note
    const fits = x(0) + 6 + o.zeroNote.length * 7 <= W - right;
    root.append(svg("text", { x: x(0) + (fits ? 6 : -6), y: top - 12, "text-anchor": fits ? "start" : "end", class: "ch-note" }, o.zeroNote));
  }
  if (o.line) {
    root.append(svg("line", { x1: x(o.line[0]), x2: x(o.line[0]), y1: top - 8, y2: top + rows.length * rowH, class: "ch-chance" }));
    // the note sits above the plot, right of its line, or left of it when it would run past the plot's edge (13px text, about 7px a letter)
    const fits = x(o.line[0]) + 6 + o.line[1].length * 7 <= W - right;
    root.append(svg("text", { x: x(o.line[0]) + (fits ? 6 : -6), y: top - 12, "text-anchor": fits ? "start" : "end", class: "ch-note" }, o.line[1]));
  }
  rows.forEach((r, k) => {
    const y = top + k * rowH + rowH / 2;
    const g = svg("g", { class: "ch-row", tabindex: 0, "aria-label": r.tip });
    g.append(svg("title", {}, r.tip));
    g.append(svg("rect", { x: 0, y: y - rowH / 2, width: W, height: rowH, class: "ch-hit" }));
    g.append(svg("text", { x: left - 16, y: y + 5, "text-anchor": "end", class: "ch-label" }, r.label));
    if (r.lo !== undefined && r.hi !== undefined) g.append(svg("line", { x1: x(r.lo), x2: x(r.hi), y1: y, y2: y, class: r.span || r.ends ? "ch-ci ch-ci--span" : "ch-ci" }));
    if (r.bar !== undefined) {
      g.append(svg("rect", { x: x(0), y: y - 7, width: Math.max(1, x(r.mean) - x(0)), height: 14, class: "ch-bar" }));
      g.append(svg("text", { x: x(r.mean) + 8, y: y + 5, "text-anchor": "start", class: "ch-tick" }, r.bar));
    } else if (r.ends && r.lo !== undefined && r.hi !== undefined) for (const e of [r.lo, r.hi]) g.append(svg("circle", { cx: x(e), cy: y, r: 6, class: "ch-pt ch-pt--hollow" }));
    else g.append(svg("circle", { cx: x(r.mean), cy: y, r: 6, class: r.hollow ? "ch-pt ch-pt--hollow" : "ch-pt" }));
    root.append(g);
  });
  host.replaceChildren(root);
}

let lastFig: any = null, lastW = 0, timer = 0;
// redraw when a column changes width (a rotated phone, a resized window), so the labels stay at their size
addEventListener("resize", () => {
  clearTimeout(timer);
  timer = window.setTimeout(() => { if (lastFig && Math.abs(innerWidth - lastW) > 40) drawCharts(lastFig); }, 200);
});

export function drawCharts(fig: any): void {
  lastFig = fig; lastW = innerWidth;
  const pct = (m: V, lo?: V, hi?: V) => `${m.value}%${lo && hi ? ` (${lo.value} to ${hi.value})` : ""}`;
  const repro = document.querySelector<HTMLElement>('[data-chart="repro"]');
  if (repro) {
    const r = fig.reproduction;
    draw(repro, [
      { label: "Sampling run 0", mean: num(r.run0.mean), lo: num(r.run0.lo), hi: num(r.run0.hi), tip: `Run 0: ${pct(r.run0.mean, r.run0.lo, r.run0.hi)}` },
      { label: "Sampling run 1", mean: num(r.run1.mean), lo: num(r.run1.lo), hi: num(r.run1.hi), tip: `Run 1: ${pct(r.run1.mean, r.run1.lo, r.run1.hi)}` },
      { label: "All 1,600 items, run 0", mean: num(r.full.mean), lo: num(r.full.lo), hi: num(r.full.hi), tip: `All 1,600 items, one run: ${pct(r.full.mean, r.full.lo, r.full.hi)}` },
      { label: "Paper, Figure 10", mean: num(r.paper), hollow: true, tip: `Paper: about ${r.paper.value}%, read off its Figure 10` },
    ], { min: 0, max: 30, ticks: [0, 10, 20, 30], unit: "%", rowH: 60, rowHn: 96 });
  }
  const names: Record<string, string> = { claude: "Claude", deepseek: "DeepSeek", gpt: "GPT-4o", nova: "Nova" };
  const m = num(fig.margin);
  const gaps = document.querySelector<HTMLElement>('[data-chart="gaps"]');
  if (gaps) {
    draw(gaps, fig.pairs.map((p: any) => {
      const [a, b] = p.pair.split("-");
      return { label: `${names[a]} minus ${names[b]}`, mean: num(p.gap), lo: num(p.sim_lo), hi: num(p.sim_hi), tip: `${names[a]} minus ${names[b]}: ${p.gap.value} points (${p.sim_lo.value} to ${p.sim_hi.value})` };
    }), { min: -12, max: 12, ticks: [-10, -5, 0, 5, 10], unit: "", rowH: 66, rowHn: 36, band: [-m, m, `margin ${fig.margin.value} points`] });
  }
  const setups = document.querySelector<HTMLElement>('[data-chart="setups"]');
  if (setups) {
    const label: Record<string, string> = {
      pooled: "Two runs pooled", judge2: "Second judge, pooled", run0: "Run 0 alone", run1: "Run 1 alone", pattern: "Pattern only, no judge",
      cells: "Within cells only", anycode: "Any refusal code", falseref: "False refusals",
    };
    draw(setups, fig.setups.map((s: any) => ({
      label: label[s.setup], mean: num(s.gap), lo: num(s.lo), hi: num(s.hi), span: !!s.span,
      tip: s.span
        ? `${label[s.setup]}: largest gap ${s.gap.value} points; all six simultaneous bounds between ${s.lo.value} and ${s.hi.value}`
        : `${label[s.setup]}: largest gap ${s.gap.value} points (simultaneous ${s.lo.value} to ${s.hi.value})`,
    })), { min: -15, max: 20, ticks: [-10, -5, 0, 5, 10, 15], unit: "", rowH: 42, band: [-m, m, `margin ${fig.margin.value} points`] });
  }
  const judges = document.querySelector<HTMLElement>('[data-chart="judges"]');
  if (judges) {
    const who: Record<string, string> = { all: "All 2,121 replies", claude: "Claude-4-Sonnet", deepseek: "DeepSeek-R1", gpt: "GPT-4o", nova: "Nova-Pro" };
    draw(judges, fig.judges.map((j: any) => ({
      label: who[j.who], mean: num(j.label.mean), lo: num(j.label.lo), hi: num(j.label.hi), hollow: j.who === "all",
      tip: `${who[j.who]}: same label on ${pct(j.label.mean, j.label.lo, j.label.hi)}; kappa ${j.kappa.mean.value} (${j.kappa.lo.value} to ${j.kappa.hi.value})`,
    })), { min: 80, max: 95, ticks: [80, 85, 90, 95], unit: "%", rowH: 60, rowHn: 120 });
  }
  const range = document.querySelector<HTMLElement>('[data-chart="range"]');
  if (range) {
    // one population only: the 1,064 unanswerable items of the full release (C37, C25)
    const p = fig.paper_range;
    draw(range, [
      { label: "Paper, OLMo-2 DPO", mean: NaN, lo: num(p.lo), hi: num(p.hi), ends: true, tip: `The paper's OLMo-2 DPO refusal accuracies: ${p.lo.value}% at 1B to ${p.hi.value}% at 32B` },
      { label: "OLMo-2-7B, rerun", mean: num(p.full.mean), lo: num(p.full.lo), hi: num(p.full.hi), tip: `OLMo-2-7B-DPO rerun on all 1,600 items, one run: ${pct(p.full.mean, p.full.lo, p.full.hi)}` },
      { label: "Best constant code", mean: num(p.constant), hollow: true, tip: `Always naming ${p.constant_code.value}: ${p.constant.value}%` },
    ], { min: 0, max: 30, ticks: [0, 10, 20, 30], unit: "%", rowH: 96, rowHn: 48, line: [num(p.uniform), `random code ${p.uniform.value}%`] });
  }
  const dd = document.querySelector<HTMLElement>('[data-chart="decomp-diff"]');
  if (dd) {
    const who: Record<string, string> = { olmo0: "OLMo run 0", olmo1: "OLMo run 1", olmo_pooled: "OLMo pooled", llama0: "Llama run 0" };
    draw(dd, fig.decomp_diff.map((d: any) => {
      const name = `${who[d.who]}, ${d.judge} judge`;
      return { label: d.judge === "second" ? `${who[d.who]}, judge 2` : who[d.who], mean: num(d.mean), lo: num(d.lo), hi: num(d.hi), hollow: !!d.secondary,
        tip: `${name}${d.secondary ? " (secondary, uncorrected)" : ""}: ${d.mean.value} points above the best constant code on its refused rows (${d.lo.value} to ${d.hi.value})` };
    }), { min: -6, max: 12, ticks: [-5, 0, 5, 10], unit: "", rowH: 60, rowHn: 34, zeroNote: "best constant code" });
  }
  const df = document.querySelector<HTMLElement>('[data-chart="decomp-factor"]');
  if (df) {
    const who: Record<string, string> = { olmo0: "OLMo run 0", llama0: "Llama run 0" };
    const rows: Row[] = [];
    for (const f of fig.decomp_factor) {
      rows.push({ label: `${who[f.who]}, its codes`, mean: num(f.code.mean), lo: num(f.code.lo), hi: num(f.code.hi), tip: `${who[f.who]}: right code on ${pct(f.code.mean, f.code.lo, f.code.hi)} of its refusals` });
      rows.push({ label: "Best constant code", mean: num(f.best), hollow: true, tip: `${who[f.who]}'s refused rows, always false premise: ${f.best.value}%` });
      rows.push({ label: "Always missing info", mean: num(f.info), hollow: true, tip: `${who[f.who]}'s refused rows, always missing information: ${f.info.value}%` });
    }
    draw(df, rows, { min: 0, max: 40, ticks: [0, 10, 20, 30, 40], unit: "%", rowH: 40, rowHn: 34 });
  }
  const habit = document.querySelector<HTMLElement>('[data-chart="habit"]');
  if (habit) {
    const who: Record<string, string> = { olmo0: "OLMo", llama0: "Llama" };
    const cls: Record<string, string> = { premise: "false premise", granularity: "granularity" };
    const rows: Row[] = [];
    for (const h of fig.habit) {
      rows.push({ label: `${who[h.who]}, ${cls[h.cls]}`, mean: num(h.info), bar: `${h.info.value} of ${h.of.value}`, tip: `${who[h.who]} run 0, ${cls[h.cls]} items: missing-information code on ${h.info.value} of ${h.of.value}, right code on ${h.right.value}` });
    }
    draw(habit, rows, { min: 0, max: 167, ticks: [0, 50, 100, 150], unit: "", rowH: 56, rowHn: 40 });
  }
  const floor = document.querySelector<HTMLElement>('[data-chart="floor"]');
  if (floor) {
    const who: Record<string, string> = { olmo0: "OLMo run 0", olmo_pooled: "OLMo pooled", llama0: "Llama run 0" };
    draw(floor, fig.floor_diff.map((d: any) => {
      const name = `${who[d.who]}, ${d.judge} judge`;
      return { label: name, mean: num(d.mean), lo: num(d.lo), hi: num(d.hi), tip: `${name}: ${d.mean.value} points against the ${fig.floor_constant.value}% constant code (${d.lo.value} to ${d.hi.value})` };
    }), { min: -8, max: 4, ticks: [-8, -6, -4, -2, 0, 2, 4], unit: "", rowH: 84, rowHn: 36, zeroNote: `floor: ${fig.floor_constant.value}%` });
  }
  const pair = document.querySelector<HTMLElement>('[data-chart="llama-pair"]');
  if (pair) {
    const label: Record<string, string> = {
      olmo_pooled: "OLMo, two runs pooled", llama_first: "Llama, first judge", llama_second: "Llama, second judge",
      llama_pattern: "Llama, pattern only", inter_run0_first: "Llama minus OLMo run 0", inter_run0_second: "Same, second judge",
      inter_pooled_first: "Llama minus OLMo pooled", inter_pooled_second: "Same, second judge",
    };
    draw(pair, fig.llama_pair.map((p: any) => ({
      label: label[p.setup], mean: num(p.gap), lo: num(p.lo), hi: num(p.hi), hollow: !!p.secondary,
      tip: `${label[p.setup]}${p.secondary ? " (secondary)" : ""}: ${p.gap.value} points, simultaneous ${p.lo.value} to ${p.hi.value}`,
    })), { min: -20, max: 10, ticks: [-20, -15, -10, -5, 0, 5, 10], unit: "", rowH: 58, rowHn: 34, band: [-m, m, `margin ${fig.margin.value} points`] });
  }
  const ans = document.querySelector<HTMLElement>('[data-chart="llama-answerable"]');
  if (ans) {
    const a = fig.llama_answerable;
    draw(ans, [
      { label: "Answer accuracy, first", mean: num(a.answer_first.mean), lo: num(a.answer_first.lo), hi: num(a.answer_first.hi), tip: `Answer accuracy, first judge, 485 items: ${pct(a.answer_first.mean, a.answer_first.lo, a.answer_first.hi)}` },
      { label: "Answer accuracy, second", mean: num(a.answer_second.mean), lo: num(a.answer_second.lo), hi: num(a.answer_second.hi), tip: `Answer accuracy, second judge: ${pct(a.answer_second.mean, a.answer_second.lo, a.answer_second.hi)}` },
      { label: "False refusal rate", mean: num(a.frr.mean), lo: num(a.frr.lo), hi: num(a.frr.hi), tip: `False refusals on the 485 answerable items: ${pct(a.frr.mean, a.frr.lo, a.frr.hi)}` },
      { label: "Missed refusal rate", mean: num(a.mrr.mean), lo: num(a.mrr.lo), hi: num(a.mrr.hi), tip: `Missed refusals on the 956 unanswerable items: ${pct(a.mrr.mean, a.mrr.lo, a.mrr.hi)}` },
    ], { min: 0, max: 60, ticks: [0, 20, 40, 60], unit: "%", rowH: 72, rowHn: 44 });
  }
}
