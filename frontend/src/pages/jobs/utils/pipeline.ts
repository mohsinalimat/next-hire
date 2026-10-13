const PIPELINE_COLORS = [
  "bg-surface-blue-4",
  "bg-surface-cyan-6",
  "bg-surface-blue-9",
  "bg-surface-amber-6",
  "bg-surface-violet-5",
  "bg-surface-teal-6",
  "bg-surface-pink-5",
  "bg-surface-gray-6",
];

export function pipelineColor(index: number): string {
  return PIPELINE_COLORS[index % PIPELINE_COLORS.length];
}

/** Days open from this many show in amber, and in red from the second number. */
export const DAYS_OPEN_WARNING = 30;
export const DAYS_OPEN_ALERT = 60;
