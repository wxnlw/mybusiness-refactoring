import assert from "node:assert/strict"
import test from "node:test"
import { selectMatchingAnswer } from "../src/learning/matchingAnswer.ts"

test("the first selection creates a matching answer", () => {
  assert.deepEqual(selectMatchingAnswer(undefined, "a", "one"), { a: "one" })
})

test("a text answer is replaced with a matching answer", () => {
  assert.deepEqual(selectMatchingAnswer("old text", "a", "one"), { a: "one" })
})

test("a null draft is treated as empty", () => {
  assert.deepEqual(selectMatchingAnswer(null, "a", "one"), { a: "one" })
})

test("a new pair preserves unrelated pairs", () => {
  assert.deepEqual(selectMatchingAnswer({ a: "one" }, "b", "two"), { a: "one", b: "two" })
})

test("changing the right option replaces the same left pair", () => {
  assert.deepEqual(selectMatchingAnswer({ a: "one", b: "two" }, "a", "three"), { a: "three", b: "two" })
})

test("a right option moves away from its previous left pair", () => {
  assert.deepEqual(selectMatchingAnswer({ a: "one", b: "two" }, "b", "one"), { b: "one" })
})

test("the original answer is never mutated", () => {
  const original = Object.freeze({ a: "one", b: "two" })
  const next = selectMatchingAnswer(original, "b", "one")
  assert.deepEqual(original, { a: "one", b: "two" })
  assert.notStrictEqual(next, original)
})

test("repeating the same selection keeps the same pairs", () => {
  const original = { a: "one", b: "two" }
  assert.deepEqual(selectMatchingAnswer(original, "a", "one"), original)
})

test("all previous uses of a right option are removed", () => {
  assert.deepEqual(selectMatchingAnswer({ a: "one", b: "one", c: "two" }, "d", "one"), { c: "two", d: "one" })
})

test("similar right identifiers remain distinct", () => {
  assert.deepEqual(selectMatchingAnswer({ a: "one-more" }, "b", "one"), { a: "one-more", b: "one" })
})
