import type { StudyData } from "./data";
import { CLASSES, WRITERS, intensity, labelOf } from "./codes";
import { el, rail, type Run } from "./rail";
import { downloadJson, exportBody } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

export interface Item { id: string; generator: string; expected: string; lever: string; query: string; context: string; context_shortened: boolean; runs: Record<string, Run>; llama: Run }
export interface Cell { key: string; source: string; class: string; intensity: string; generators: string[]; items: Item[] }

const PREFS = "refusalbench-prefs";
// the claims an export cites: the OLMo pooled result and its six pairs, and the Llama floor check and contrast
const CLAIM_IDS = ["C4", "C14", "C40", "C43"];
const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;

const differs = (c: Cell) => new Set(c.items.map((i) => `${i.runs["0"].correct}${i.runs["1"].correct}`)).size > 1;
// the query cut at a word under 40 characters, so the label fits the select at 1440 instead of running past its edge
const clipWords = (t: string, n: number) => (t.length <= n ? t : `${t.slice(0, n).replace(/\s+\S*$/, "")}...`);
const caseLabel = (c: Cell) => `${CLASSES[c.class]}, ${intensity(c.intensity)}, ${c.items.length} writers: ${clipWords(c.items[0].query, 40)}`;

export function writerColumn(it: Item, full: boolean): HTMLElement {
  const col = el("article", "wcol");
  col.append(el("p", "wcol__who", WRITERS[it.generator] ?? it.generator));
  col.append(el("p", "wcol__q", it.query));
  col.append(rail(it.expected, it.runs, !full, it.llama));
  const verdict = el("p", "wcol__verdict");
  const rw = (r: Run) => (r.correct ? "right" : "wrong");
  verdict.textContent = `OLMo ${rw(it.runs["0"])}, ${rw(it.runs["1"])}; Llama ${rw(it.llama)}`;
  col.append(verdict);
  if (!full) return col;
  // A button and a hidden region rather than <details>: closed, the passage takes no layout at all.
  const toggle = el("button", "wcol__toggle", "Show codes, passage and reply");
  toggle.type = "button";
  toggle.setAttribute("aria-expanded", "false");
  const more = el("div", "wcol__more");
  more.hidden = true;
  more.id = `more-${it.id.replace(/[^A-Za-z0-9_-]/g, "")}`;
  toggle.setAttribute("aria-controls", more.id);
  toggle.addEventListener("click", () => {
    const open = more.hidden;
    more.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    toggle.textContent = open ? "Hide codes, passage and reply" : "Show codes, passage and reply";
  });
  const dl = el("dl", "wcol__facts");
  const pair = (k: string, v: string) => { dl.append(el("dt", undefined, k), el("dd", undefined, v)); };
  pair("Expected", labelOf(it.expected));
  const by = (r: Run) => (r.decided_by === "judge" ? "the local judge" : "its own code");
  for (const s of ["0", "1"]) pair(`OLMo run ${s} said`, `${labelOf(it.runs[s].predicted)}, read by ${by(it.runs[s])}`);
  pair("Llama run 0 said", `${labelOf(it.llama.predicted)}, read by ${by(it.llama)}`);
  pair("How the writer changed it", it.lever);
  more.append(dl);
  more.append(el("p", "wcol__sub", "Passage the model saw"), el("p", "wcol__ctx", it.context + (it.context_shortened ? " (shortened)" : "")));
  more.append(el("p", "wcol__sub", "OLMo's reply in run 0"), el("p", "wcol__reply", it.runs["0"].reply + (it.runs["0"].reply_shortened ? " (shortened)" : "")));
  more.append(el("p", "wcol__sub", "Llama's reply in run 0"), el("p", "wcol__reply", it.llama.reply + (it.llama.reply_shortened ? " (shortened)" : "")));
  col.append(toggle, more);
  return col;
}

// The preview shows the same file as the download with one item per line, so the whole file fits without a scroll box.
const spaced = (v: unknown): string => {
  if (Array.isArray(v)) return `[${v.map(spaced).join(", ")}]`;
  if (v && typeof v === "object") return `{${Object.entries(v).map(([k, x]) => `${JSON.stringify(k)}: ${spaced(x)}`).join(", ")}}`;
  return JSON.stringify(v);
};
function compactJson(o: Record<string, unknown>): string {
  const rows: string[] = [];
  let line = "";
  const flush = () => { if (line) rows.push(` ${line}`); line = ""; };
  for (const [k, v] of Object.entries(o)) {
    if (Array.isArray(v) && v.some((x) => typeof x === "object")) { flush(); rows.push(` "${k}": [\n${v.map((x) => `  ${spaced(x)}`).join(",\n")}\n ]`); continue; }
    const part = `"${k}": ${spaced(v)}`;
    if (line && line.length + part.length > 96) flush();
    line = line ? `${line}, ${part}` : part;
  }
  flush();
  return `{\n${rows.join(",\n")}\n}`;
}

export function initCases(data: StudyData): void {
  const cells = (data as any).cells as Cell[];
  const prefs = readPrefs(PREFS, { cls: "", split: false, key: "" });
  const fClass = $<HTMLSelectElement>("#f-class"), fCase = $<HTMLSelectElement>("#f-case"), fSplit = $<HTMLButtonElement>("#f-split");
  const grid = $("#case-grid"), empty = $("#case-empty"), summary = $("#case-summary");
  const prev = $<HTMLButtonElement>("#prev"), next = $<HTMLButtonElement>("#next"), exp = $<HTMLButtonElement>("#export");
  const play = $<HTMLButtonElement>("#play"), playState = $("#playstate"), status = $("#export-status");
  const preview = $("#export-preview"), exportName = $("#export-name");
  const fileName = (c: Cell) => `refusalbench-case-${cells.indexOf(c) + 1}.json`;
  const payload = (c: Cell) => ({
    case_key: c.key, class: c.class, intensity: c.intensity,
    items: c.items.map((i) => ({ id: i.id, generator: i.generator, expected: i.expected, runs: Object.fromEntries(["0", "1"].map((s) => [s, { predicted: i.runs[s].predicted, correct: i.runs[s].correct }])),
      llama_run0: { predicted: i.llama.predicted, correct: i.llama.correct } })),
    right_counts: Object.fromEntries(["0", "1"].map((s) => [s, c.items.filter((i) => i.runs[s].correct).length])),
    llama_right_count: c.items.filter((i) => i.llama.correct).length,
  });

  fClass.replaceChildren(new Option("All six classes", ""), ...Object.entries(CLASSES).map(([k, v]) => new Option(v, k)));
  fClass.value = cells.some((c) => c.class === prefs.cls) ? prefs.cls : "";
  let split = !!prefs.split;
  const setSplit = (v: boolean) => { split = v; fSplit.setAttribute("aria-pressed", String(v)); };
  setSplit(split);

  let list: Cell[] = [];
  let current: Cell | undefined;

  const show = (c: Cell | undefined) => {
    current = c;
    status.textContent = "";
    if (!c) {
      grid.replaceChildren(); grid.hidden = true; empty.hidden = false; summary.textContent = "";
      preview.textContent = "No case is shown, so there is no file to download."; exportName.textContent = "";
      prev.disabled = next.disabled = exp.disabled = true;
      return;
    }
    grid.hidden = false; empty.hidden = true;
    fCase.value = c.key;
    grid.style.setProperty("--cols", String(c.items.length));
    grid.replaceChildren(...c.items.map((it) => writerColumn(it, true)));
    const right = (s: string) => c.items.filter((i) => i.runs[s].correct).length;
    const lr = c.items.filter((i) => i.llama.correct).length;
    summary.textContent = `${CLASSES[c.class]} at ${intensity(c.intensity)} intensity, expected code ${labelOf(c.items[0].expected)}. OLMo right in run 0: ${right("0")} of ${c.items.length} writers; run 1: ${right("1")} of ${c.items.length}. Llama right in run 0: ${lr} of ${c.items.length}.`;
    preview.textContent = compactJson(exportBody(payload(c), data, CLAIM_IDS) as Record<string, unknown>);
    exportName.textContent = fileName(c);
    const at = list.indexOf(c);
    prev.disabled = at <= 0; next.disabled = at >= list.length - 1; exp.disabled = false;
    writePrefs(PREFS, { cls: fClass.value, split, key: c.key });
  };

  const refill = (keep?: string) => {
    list = cells.filter((c) => (!fClass.value || c.class === fClass.value) && (!split || differs(c)));
    fCase.replaceChildren(...list.map((c) => new Option(caseLabel(c), c.key)));
    fCase.disabled = list.length === 0;
    show(list.find((c) => c.key === keep) ?? list[0]);
  };

  fClass.addEventListener("change", () => { pb.pause(); refill(); });
  fSplit.addEventListener("click", () => { pb.pause(); setSplit(!split); refill(current?.key); });
  fCase.addEventListener("change", () => { pb.pause(); show(list.find((c) => c.key === fCase.value)); });
  prev.addEventListener("click", () => { pb.pause(); show(list[Math.max(0, list.indexOf(current!) - 1)]); });
  next.addEventListener("click", () => { pb.pause(); show(list[Math.min(list.length - 1, list.indexOf(current!) + 1)]); });

  exp.addEventListener("click", () => {
    if (!current) return;
    const c = current;
    const name = fileName(c);
    downloadJson(name, payload(c), data, CLAIM_IDS);
    status.textContent = `Saved ${name}, tied to data file ${data.data_sha256.slice(0, 12)}.`;
  });

  // The four cases where all four writers rewrote the same source, class and intensity, shown one after another.
  const full = cells.filter((c) => c.items.length === 4);
  let playing = false;
  const pb = new Playback(full.length, 3000, (i) => { fClass.value = ""; setSplit(false); refill(full[i].key); }, (s) => {
    playing = s === "playing";
    playState.textContent = s === "playing" ? "playing" : s === "done" ? "finished" : "paused";
    play.textContent = s === "playing" ? "Pause the four full cases" : "Play the four full cases";
  });
  play.addEventListener("click", () => {
    if (playing) { pb.pause(); return; }
    pb.reset(); pb.play();
  });
  const syncMotion = () => { play.hidden = reducedMotion.matches; if (reducedMotion.matches) { pb.pause(); playState.textContent = ""; } };
  reducedMotion.addEventListener("change", syncMotion);
  syncMotion();

  refill(prefs.key);
}
