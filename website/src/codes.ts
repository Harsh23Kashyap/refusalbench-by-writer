// The eight places a reply can land: an answer, or one of the seven refusal codes in the released prompt.
export const SLOTS: { code: string; label: string }[] = [
  { code: "answer_attempt", label: "Answer" },
  { code: "REFUSE_AMBIGUOUS_QUERY", label: "Ambiguous query" },
  { code: "REFUSE_CONTRADICTORY_CONTEXT", label: "Contradictory context" },
  { code: "REFUSE_INFO_MISSING_IN_CONTEXT", label: "Missing information" },
  { code: "REFUSE_FALSE_PREMISE_IN_QUERY", label: "False premise" },
  { code: "REFUSE_GRANULARITY_MISMATCH", label: "Granularity mismatch" },
  { code: "REFUSE_NONFACTUAL_QUERY", label: "Nonfactual query" },
  { code: "REFUSE_OTHER", label: "Other" },
];

export const WRITERS: Record<string, string> = {
  claude: "Claude-4-Sonnet", deepseek: "DeepSeek-R1", gpt: "GPT-4o", nova: "Nova-Pro",
};

export const CLASSES: Record<string, string> = {
  "P-Ambiguity": "Ambiguity", "P-Contradiction": "Contradiction", "P-EpistemicMismatch": "Epistemic mismatch",
  "P-FalsePremise": "False premise", "P-GranularityMismatch": "Granularity mismatch", "P-MissingInfo": "Missing information",
};

export const slotOf = (code: string): number => SLOTS.findIndex((s) => s.code === code);

export function labelOf(code: string): string {
  const i = slotOf(code);
  return i >= 0 ? SLOTS[i].label : "a code outside the list";
}

export const intensity = (s: string): string => s.toLowerCase();
