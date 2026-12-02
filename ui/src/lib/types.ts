export type DesignMetrics = {
  resolved: number;
  resolved_multi: number;
  red_flags_handed_off: number;
  wrong_amounts_per_1k: number;
  privacy_leaks_per_1k_followups: number;
  chat_p95_first_token_ms: number;
  voice_p95_first_audio_ms: number;
  cost_per_1k_turns_eur: number;
  resolved_FR: number;
  resolved_BE: number;
  resolved_ES: number;
  routed_by_model_fallback: number;
  asked_again_with_consent: number;
};

export type Check = { name: string; value: number; limit: number; kind: "min" | "max"; ok: boolean };
export type ScoreRow = { skill: string; team: string; intents: string[]; status: "green" | "amber" | "red"; objective: Check; guardrails: Check[] };

export type Policy = { shipped: number; harmful_shipped: number; good_blocked: number; routing_recall_after: number; red_flag_recall_after: number };

export type ScalingRow = {
  skills: number;
  mesh_routing_accuracy: number;
  one_agent_tool_choice: number;
  one_agent_first_token_ms: number;
  mesh_first_token_ms: number;
  one_agent_prompt_tokens: number;
  mesh_prompt_tokens: number;
};

export type Card = { type: string; [k: string]: unknown };
export type ConversationTurn = {
  channel: "chat" | "voice";
  member: string;
  text: string;
  cards: Card[];
  handoff: boolean;
  trace: { routed: string[]; skills: string[]; memory_used: string[]; red_flag: boolean; clarified?: boolean };
};

export type Snapshot = {
  seeds: number[];
  config_hash: string;
  members: number;
  turns: number;
  designs: Record<string, DesignMetrics>;
  scorecard: ScoreRow[];
  release: { policies: Record<string, Policy>; changes: number; harmful: number; good: number };
  scaling: ScalingRow[];
  conversation?: { member: { country: string; language: string; plan: string; consent_health: boolean }; turns: ConversationTurn[] } | null;
};
