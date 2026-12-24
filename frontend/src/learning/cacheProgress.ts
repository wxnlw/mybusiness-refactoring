import type { LearningProgress, TrackBundle, TrackStep } from "../api/learning"

export function applyTrackProgress(
  bundle: TrackBundle,
  update: LearningProgress["tracks"][number],
): TrackBundle {
  function availability<T extends TrackStep>(step: T): T {
    return {
      ...step,
      can_credit:
        step.credit_source !== "earned" &&
        (step.optional_by_diagnostic || step.id === update.next_required_step_id),
    }
  }
  return {
    track: { ...bundle.track, ...update, steps: bundle.track.steps.map(availability) },
    lessons: bundle.lessons.map(availability),
  }
}
