import { SLOTS, labelOf, slotOf } from "./codes";

export interface Run { predicted: string; correct: number; kind: string; decided_by: string; outcome: string; reply: string; reply_shortened: boolean; reply_chars: number }

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};
export { el };

// The verdict rail: eight slots, the expected one outlined; OLMo run 0 a dot, run 1 a ring, Llama run 0 a square.
// An off-list code sits past the rail's end; colours come from CSS classes.
const NS = "http://www.w3.org/2000/svg";
const node = (tag: string, attrs: Record<string, string | number>): SVGElement => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  return n;
};

export function rail(expected: string, runs: Record<string, Run>, compact = false, llama?: Run): HTMLElement {
  const wrap = el("div", compact ? "vrail vrail--compact" : "vrail");
  const cellW = 20, gap = 2, h = compact ? 18 : 24, W = SLOTS.length * (cellW + gap) + 16;
  const said = (who: string, r: Run) => `${who} ${labelOf(r.predicted)}, ${r.correct ? "right" : "wrong"}`;
  const marks: [string, Run][] = [["0", runs["0"]], ["1", runs["1"]], ...(llama ? [["L", llama] as [string, Run]] : [])];
  const label = `Expected ${labelOf(expected)}; ${said("OLMo run 0", runs["0"])}; ${said("OLMo run 1", runs["1"])}${llama ? `; ${said("Llama run 0", llama)}` : ""}.`;
  const svg = node("svg", { viewBox: `0 0 ${W} ${h}`, class: "vrail__svg", role: "img", "aria-label": label, focusable: "false" });
  const want = slotOf(expected);
  const at = (r: Run) => { const i = slotOf(r.predicted); return i < 0 ? SLOTS.length : i; };
  for (let i = 0; i <= SLOTS.length; i++) {
    const x = i * (cellW + gap), w = i === SLOTS.length ? 16 : cellW;
    svg.append(node("rect", { x: x + 0.5, y: 0.5, width: w - 1, height: h - 1, rx: 3, class: i === SLOTS.length ? "vr-off" : i === want ? "vr-cell vr-cell--want" : "vr-cell" }));
    // the marks that land in this slot sit side by side, 5px apart, centred in the slot
    const here = marks.filter(([, r]) => at(r) === i);
    here.forEach(([s], k) => {
      const cx = x + w / 2 + (k - (here.length - 1) / 2) * (here.length > 2 ? 5.5 : 8), r = compact ? 2.75 : 3.25;
      if (s === "L") svg.append(node("rect", { x: cx - r, y: h / 2 - r, width: 2 * r, height: 2 * r, class: "vr-sq" }));
      else svg.append(node("circle", { cx, cy: h / 2, r, class: s === "0" ? "vr-dot" : "vr-ring" }));
    });
  }
  wrap.append(svg);
  return wrap;
}
