import test from "node:test"
import assert from "node:assert/strict"
import { PendingAnswer } from "../src/pages/TrackLessonPage/pendingAnswer.ts"

function setup() {
  const values = new Map()
  const storage = {
    getItem: key => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
    removeItem: key => values.delete(key),
  }
  let counter = 0
  const begin = (answer, user = "me", step = "a") =>
    PendingAnswer.begin(storage, user, step, answer, () => String(++counter))
  return { begin, values }
}

test("same answer after a network error reuses its key", () => {
  const { begin } = setup()
  assert.equal(begin({ a: "b" }).id, begin({ a: "b" }).id)
})

test("editing an answer allocates another key", () => {
  const { begin } = setup()
  assert.notEqual(begin("text").id, begin("text ").id)
})

test("a successful request releases both entries", () => {
  const { begin, values } = setup()
  const request = begin("one")
  request.clear()
  assert.equal(values.size, 0)
  assert.notEqual(begin("one").id, request.id)
})

test("two accounts and two steps remain independent", () => {
  const { begin } = setup()
  const first = begin("one")
  const second = begin("one", "other")
  const third = begin("one", "me", "b")
  assert.equal(new Set([first.id, second.id, third.id]).size, 3)
  first.clear()
  assert.equal(second.id, begin("one", "other").id)
})

test("existing session data survives the change", () => {
  const { begin, values } = setup()
  values.set("learning-request:me:a", "old-id")
  values.set("learning-request:me:a:answer", '"one"')
  assert.equal(begin("one").id, "old-id")
})

test("orphaned key without answer is replaced", () => {
  const { begin, values } = setup()
  values.set("learning-request:me:a", "old-id")
  assert.equal(begin("one").id, "a:1")
})
