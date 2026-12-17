import assert from "node:assert/strict"
import test from "node:test"
import {
  isQuestionnaireComplete,
  projectQuestionnaire,
  questionnaireFields,
  questionnaireForm,
} from "../src/projects/questionnaire.ts"

const keys = ["title", "industry", "stage", "audience", "problem", "solution_benefit", "mentor_request"]

function filledProject() {
  return {
    title: "Title",
    industry: "Industry",
    stage: "Stage",
    audience: "Audience",
    problem: "Problem",
    solution_benefit: "Benefit",
    mentor_request: "Request",
    project_audience: "startup",
    id: "project-id",
    status: "draft",
    saved_at_ms: 123,
  }
}

test("the field catalog preserves form order and input types", () => {
  assert.deepEqual(questionnaireFields.map(({ key }) => key), keys)
  assert.deepEqual(questionnaireFields.map(({ multiline }) => Boolean(multiline)), [
    false, false, false, true, true, true, true,
  ])
})

test("a new form starts with empty text and the profile audience", () => {
  const form = questionnaireForm("self_employed")
  assert.deepEqual(keys.map((key) => form[key]), keys.map(() => ""))
  assert.equal(form.project_audience, "self_employed")
})

test("hydration converts null text to empty strings and preserves project audience", () => {
  const source = { ...filledProject(), title: null, problem: null }
  const form = questionnaireForm("student", source)
  assert.equal(form.title, "")
  assert.equal(form.problem, "")
  assert.equal(form.industry, source.industry)
  assert.equal(form.project_audience, "startup")
  assert.equal(source.title, null)
})

test("hydration falls back to the profile when project audience is null", () => {
  assert.equal(questionnaireForm("student", { ...filledProject(), project_audience: null }).project_audience, "student")
})

test("recommendation projection keeps nulls and excludes project metadata", () => {
  const source = { ...filledProject(), title: null, problem: null }
  const projected = projectQuestionnaire(source)
  assert.equal(projected.title, null)
  assert.equal(projected.problem, null)
  assert.equal(projected.project_audience, "startup")
  assert.deepEqual(Object.keys(projected).sort(), [...keys, "project_audience"].sort())
  assert.equal(source.id, "project-id")
})

test("both screens accept a fully populated questionnaire", () => {
  assert.equal(isQuestionnaireComplete(filledProject(), true), true)
  assert.equal(isQuestionnaireComplete(filledProject(), false), true)
})

test("each missing text field blocks both screens", () => {
  for (const key of keys) {
    for (const value of [null, ""]) {
      const source = { ...filledProject(), [key]: value }
      assert.equal(isQuestionnaireComplete(source, true), false, key)
      assert.equal(isQuestionnaireComplete(source, false), false, key)
    }
  }
})

test("brief rejects whitespace while matching retains its truthiness check", () => {
  for (const key of keys) {
    const source = { ...filledProject(), [key]: "  " }
    assert.equal(isQuestionnaireComplete(source, true), false, key)
    assert.equal(isQuestionnaireComplete(source, false), true, key)
  }
})

test("completeness does not depend on audience category or metadata", () => {
  const source = { ...filledProject(), project_audience: null, status: null }
  assert.equal(isQuestionnaireComplete(source, true), true)
  assert.equal(isQuestionnaireComplete(source, false), true)
})
