import type { LearningAnswer } from "../api/learning"

// Одна правая опция принадлежит только одному левому пункту.
export function selectMatchingAnswer(
  answer: LearningAnswer | null | undefined,
  leftId: string,
  rightId: string,
): Record<string, string> {
  const next = { ...(typeof answer === "object" && answer ? answer : {}) }
  for (const key of Object.keys(next)) if (next[key] === rightId) delete next[key]
  next[leftId] = rightId
  return next
}
