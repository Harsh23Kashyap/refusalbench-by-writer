import "@fontsource/instrument-serif/400.css";
import "@fontsource-variable/instrument-sans/wght.css";
import "./base.css";
import "./styles.css";
import { loadData, type StudyData } from "./data";
import type { Cell } from "./cases";
import { CLASSES, WRITERS, intensity, labelOf } from "./codes";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const winBody = document.querySelector<HTMLElement>("#win-body")!;
const winMeta = document.querySelector<HTMLElement>("#win-meta")!;

// Each part renders in its own task, so no single long task blocks input while the saved results arrive.
const yieldTask = () => new Promise<void>((r) => setTimeout(r, 0));

// The case viewer and the charts load as their own chunk, after the hero's words, so they stay off the first paint.
const views = () => Promise.all([import("./cases"), import("./charts")]);

async function render(data: StudyData): Promise<void> {
  const [{ initCases, writerColumn }, { drawCharts }] = await views();
  const cells = (data as any).cells as Cell[];
  // The hero shows the four-writer case whose writers wrote the most different questions.
  const full = cells.filter((c) => c.items.length === 4);
  const spread = (c: Cell) => new Set(c.items.map((i) => i.query)).size;
  const first = full.sort((x, y) => spread(y) - spread(x))[0] ?? cells[0];
  winMeta.textContent = `${CLASSES[first.class]}, ${intensity(first.intensity)} intensity`;
  winBody.replaceChildren(...first.items.map((it) => writerColumn(it, false)));
  winBody.removeAttribute("aria-hidden");
  await yieldTask();
  drawCharts((data as any).figures);
  await yieldTask();
  initCases(data);
  await yieldTask();
  renderDuplicate((data as any).duplicate);
}

// The released pair with one input and two gold labels, read from data.json (build/project_data.py).
function renderDuplicate(d: any): void {
  const body = document.querySelector<HTMLElement>("#dup-body");
  if (!body || !d) return;
  const el = (tag: string, cls: string, text?: string) => { const n = document.createElement(tag); n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const gold = (c: string) => (c === "ANSWER_CORRECTLY" ? "Answer" : labelOf(c));
  const rows = el("div", "dup__rows");
  d.items.forEach((it: any, k: number) => {
    const row = el("article", "dup__row");
    row.append(el("p", "wcol__who", `Row ${k + 1}: ${CLASSES[it.class] ?? it.class}, ${intensity(it.intensity)}`));
    const dl = el("dl", "wcol__facts");
    const pair = (a: string, b: string) => dl.append(el("dt", "", a), el("dd", "", b));
    pair("Gold label", `${gold(it.expected)} (${it.expected})`);
    pair("How the writer changed it", it.lever);
    pair("Verifier votes", it.votes.map((v: string[]) => `${WRITERS[v[0]] ?? v[0]} ${v[1]}`).join(", "));
    row.append(dl);
    rows.append(row);
  });
  const removed = d.redaction.name + d.redaction.email + d.redaction.phone;
  body.replaceChildren(
    el("p", "wcol__sub", "Query, the same in both rows"), el("p", "dup__q", d.query),
    el("p", "wcol__sub", "Passage, the same in both rows"), el("p", "wcol__ctx", d.context.replace(/\n[ \t]+/g, "\n")),
    rows,
    el("p", "dup__note", removed ? "Full personal names in the passage are removed, as in the cases below." : "Run through the same name, email and phone redaction as the cases below; nothing needed removing here."),
  );
}

let started = false;
async function start(): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    if (!started) await render(data);
    started = true;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    status.hidden = true;
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    status.hidden = true;
    errorBox.hidden = false;
    const dup = document.querySelector<HTMLElement>("#dup-status");
    if (dup) dup.textContent = "The saved results could not load. Use Retry loading at the top of the page.";
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());

// The 800 KB results file waits until the hero's words have entered and painted (at most 4 s), so it never competes with them.
function afterHero(go: () => void): void {
  const hero = document.querySelector(".hero[data-enter]");
  if (!hero || hero.classList.contains("is-entered")) return go();
  let fired = false;
  const once = () => { if (!fired) { fired = true; obs.disconnect(); setTimeout(go, 400); } };
  const obs = new MutationObserver(() => { if (hero.classList.contains("is-entered")) once(); });
  obs.observe(hero, { attributes: true, attributeFilter: ["class"] });
  setTimeout(once, 4000);
}
afterHero(() => void start());
