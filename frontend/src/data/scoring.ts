import { call } from "frappe-ui";
import { refreshAll, useCachedCall } from "./call";
import { AiProvider } from "../constants";

const API = "next_hire.api.scoring.";

export type AiProviderValue = typeof AiProvider[keyof typeof AiProvider];

export type SendableField = {
  fieldname: string;
  label: string;
  fieldtype: string;
  /** Hidden on the form; still offered, marked as hidden. */
  hidden: 0 | 1;
};

export type ScoringState = {
  enabled: boolean;
  provider: AiProviderValue;
  /** The OpenAI-compatible API, without the trailing slash. Unused for Anthropic. */
  base_url: string | null;
  model: string | null;
  /** How much the AI assessment counts next to the skills match, which counts 1. */
  weight: number;
  /** A key is saved. The key itself never comes to the browser. */
  has_api_key: boolean;
  /** Field names sent as the job and the candidate, in order. */
  job_fields: string[];
  candidate_fields: string[];
  options: { job: SendableField[]; candidate: SendableField[] };
  /** Model calls made today, and the day's limit (`ai_daily_limit`; null for none). */
  calls_today: number;
  daily_limit: number | null;
  /** The most tokens Claude may use per candidate (`ai_max_tokens`), thinking included. */
  max_tokens: number;
  can_write: boolean;
  /** May use Test connection (System Manager): the server calls the address typed. */
  can_test: boolean;
};

export type ScoringValues = {
  enabled: boolean;
  provider: AiProviderValue;
  base_url: string;
  model: string;
  weight: number;
  /** Empty keeps the saved key (for the same provider and API address). */
  api_key: string;
  /** The most model calls a day; null for no limit. */
  daily_limit: number | null;
  /** Claude's output cap, thinking included; null for the default. */
  max_tokens: number | null;
  job_fields: string[];
  candidate_fields: string[];
};

export function useScoring() {
  return useCachedCall<ScoringState>(API + "get_scoring", () => ({}));
}

// A change to what is scored matches every candidate again in the background (`rescored`);
// `refreshAll` shows the new setting on every open page now, and the scores as they come
// in on the next reload.
export async function saveScoring(
  values: ScoringValues
): Promise<{ rescored: boolean }> {
  const result = await call<{ rescored: boolean }>(API + "save_scoring", {
    ...values,
    enabled: values.enabled ? 1 : 0,
  });
  refreshAll();
  return result;
}

export async function testScoring(
  values: Pick<ScoringValues, "provider" | "base_url" | "model" | "api_key">
): Promise<void> {
  await call(API + "test_scoring", values);
}
