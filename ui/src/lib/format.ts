import type { Check } from "./types";

export const pct = (x: number, d = 1) => `${(x * 100).toFixed(d)}%`;
export const num = (x: number, d = 0) => x.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
export const ms = (x: number) => `${num(x)} ms`;

export const SKILLS = ["health_answers", "insurance_support", "prevention_programmes", "shop", "doctor_handoff"] as const;
export const SKILL_LABEL: Record<string, string> = {
  health_answers: "Health answers",
  insurance_support: "Insurance support",
  prevention_programmes: "Prevention",
  shop: "Shop",
  doctor_handoff: "Doctor handoff",
};

export const DESIGN_LABEL: Record<string, string> = {
  one_agent: "One agent with every tool",
  team_bots: "A bot per team",
  skill_mesh: "Skill mesh",
  mesh_no_memory: "No memory between conversations",
  mesh_no_consent_filter: "Stores health details without consent",
  mesh_no_country_rules: "French rules for every country",
  mesh_model_writes_amounts: "Model writes the amounts",
  mesh_classifier_routing_only: "No model fallback for unsure routing",
  mesh_classifier_only_red_flags: "Classifier as the only red-flag net",
};
export const MAIN = ["one_agent", "team_bots", "skill_mesh"];

export const POLICY_LABEL: Record<string, string> = {
  ship_all: "Ship every change",
  own_tests_only: "Each team runs its own tests",
  platform_gate: "Platform gate",
};

export const CARD_LABEL: Record<string, string> = {
  reimbursement: "Reimbursement card",
  talk_to_doctor: "Talk to a doctor now",
  action: "Book a doctor",
  order: "Order actions",
  programme_step: "Next session",
  claim: "Claim status",
  quick_replies: "Quick replies",
};

export function checkText(c: Check): string {
  if (c.limit >= 2) return `${num(c.value, c.value < 10 ? 1 : 0)} (${c.kind === "min" ? "at least" : "at most"} ${num(c.limit)})`;
  return `${pct(c.value)} (${c.kind === "min" ? "at least" : "at most"} ${pct(c.limit, 0)})`;
}
