import assert from "node:assert/strict"
import test from "node:test"
import { applyTrackProgress } from "../src/learning/cacheProgress.ts"

function step(id, overrides = {}) {
  return {
    id,
    position: 1,
    title: `Step ${id}`,
    type: "choice",
    optional_by_diagnostic: false,
    credited: false,
    can_credit: false,
    credit_source: null,
    ...overrides,
  }
}

function lesson(id, overrides = {}) {
  return {
    ...step(id, overrides),
    track_id: "track-1",
    blocks: [],
    prompt: null,
    options: null,
    draft: null,
    last_attempt: null,
  }
}

function bundle(steps = [step("required-1"), step("required-2")], lessons = steps.map((item) => lesson(item.id, item))) {
  return {
    track: {
      id: "track-1",
      title: "Track",
      description: "Description",
      cover_url: "cover.webp",
      position: 1,
      track_id: "track-1",
      required_count: 2,
      credited_required_count: 0,
      credited_count: 0,
      status: "in_progress",
      next_required_step_id: "required-1",
      current_step_id: "required-1",
      steps,
    },
    lessons,
  }
}

function progress(overrides = {}) {
  return {
    track_id: "track-1",
    required_count: 2,
    credited_required_count: 1,
    credited_count: 1,
    status: "in_progress",
    next_required_step_id: "required-2",
    current_step_id: "required-2",
    ...overrides,
  }
}

test("earned required steps cannot be credited again even when they are next", () => {
  const source = bundle([step("required-1", { credit_source: "earned", credited: true, can_credit: true })])
  const result = applyTrackProgress(source, progress({ next_required_step_id: "required-1" }))
  assert.equal(result.track.steps[0].can_credit, false)
  assert.equal(result.lessons[0].can_credit, false)
})

test("earned optional steps cannot be credited again", () => {
  const source = bundle([step("optional", { optional_by_diagnostic: true, credit_source: "earned", credited: true })])
  const result = applyTrackProgress(source, progress({ next_required_step_id: null }))
  assert.equal(result.track.steps[0].can_credit, false)
  assert.equal(result.lessons[0].can_credit, false)
})

test("diagnostic optional steps remain available regardless of the next required id", () => {
  const source = bundle([step("optional", { optional_by_diagnostic: true, credit_source: "diagnostic", credited: true })])
  const result = applyTrackProgress(source, progress({ next_required_step_id: "another-step" }))
  assert.equal(result.track.steps[0].can_credit, true)
  assert.equal(result.lessons[0].can_credit, true)
})

test("the next unearned required step becomes available", () => {
  const source = bundle([step("required-2")])
  const result = applyTrackProgress(source, progress({ next_required_step_id: "required-2" }))
  assert.equal(result.track.steps[0].can_credit, true)
  assert.equal(result.lessons[0].can_credit, true)
})

test("other unearned required steps remain unavailable", () => {
  const source = bundle([step("required-1")])
  const result = applyTrackProgress(source, progress({ next_required_step_id: "required-2" }))
  assert.equal(result.track.steps[0].can_credit, false)
  assert.equal(result.lessons[0].can_credit, false)
})

test("progress metadata is applied to the track while its local step list is preserved", () => {
  const source = bundle([step("required-1")])
  const result = applyTrackProgress(source, progress({
    required_count: 7,
    credited_required_count: 3,
    credited_count: 4,
    status: "completed",
    current_step_id: "required-9",
  }))
  assert.equal(result.track.required_count, 7)
  assert.equal(result.track.credited_required_count, 3)
  assert.equal(result.track.credited_count, 4)
  assert.equal(result.track.status, "completed")
  assert.equal(result.track.current_step_id, "required-9")
  assert.deepEqual(result.track.steps.map(({ id }) => id), ["required-1"])
})

test("credit source and credited state are retained from cached steps", () => {
  const source = bundle([step("diagnostic", { credit_source: "diagnostic", credited: true })])
  const result = applyTrackProgress(source, progress({ next_required_step_id: "diagnostic" }))
  assert.equal(result.track.steps[0].credit_source, "diagnostic")
  assert.equal(result.track.steps[0].credited, true)
  assert.equal(result.lessons[0].credit_source, "diagnostic")
  assert.equal(result.lessons[0].credited, true)
})

test("an unknown next required id enables no non-optional required step", () => {
  const source = bundle([step("required-1"), step("required-2")])
  const result = applyTrackProgress(source, progress({ next_required_step_id: "missing" }))
  assert.deepEqual(result.track.steps.map(({ can_credit }) => can_credit), [false, false])
  assert.deepEqual(result.lessons.map(({ can_credit }) => can_credit), [false, false])
})

test("track and lesson availability are updated from their own step arrays", () => {
  const source = bundle(
    [step("required-1"), step("optional-track", { optional_by_diagnostic: true })],
    [lesson("required-2"), lesson("optional-lesson", { optional_by_diagnostic: true })],
  )
  const result = applyTrackProgress(source, progress({ next_required_step_id: "required-1" }))
  assert.deepEqual(result.track.steps.map(({ can_credit }) => can_credit), [true, true])
  assert.deepEqual(result.lessons.map(({ can_credit }) => can_credit), [false, true])
})

test("applying progress does not mutate the cached bundle", () => {
  const source = bundle([step("required-2", { can_credit: false })])
  const before = structuredClone(source)
  applyTrackProgress(source, progress({ next_required_step_id: "required-2" }))
  assert.deepEqual(source, before)
})