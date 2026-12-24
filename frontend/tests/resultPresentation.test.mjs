import assert from "node:assert/strict"
import test from "node:test"
import { resultTrackPresentation } from "../src/learning/resultPresentation.ts"

test("index zero presents the idea track", () => {
  assert.deepEqual(resultTrackPresentation(0), { title: "Проверка идеи", icon: "idea" })
})

test("index one presents the MVP track", () => {
  assert.deepEqual(resultTrackPresentation(1), { title: "Запуск MVP", icon: "mvp" })
})

test("index two presents the sales track", () => {
  assert.deepEqual(resultTrackPresentation(2), { title: "Первые продажи", icon: "sales" })
})

test("first out-of-range positive index keeps the icon fallback and has no title", () => {
  assert.deepEqual(resultTrackPresentation(3), { title: undefined, icon: "idea" })
})

test("larger out-of-range positive index keeps the icon fallback and has no title", () => {
  assert.deepEqual(resultTrackPresentation(99), { title: undefined, icon: "idea" })
})

test("negative index keeps the icon fallback and has no title", () => {
  assert.deepEqual(resultTrackPresentation(-1), { title: undefined, icon: "idea" })
})

test("fractional index keeps the icon fallback and has no title", () => {
  assert.deepEqual(resultTrackPresentation(0.5), { title: undefined, icon: "idea" })
})

test("NaN keeps the icon fallback and has no title", () => {
  assert.deepEqual(resultTrackPresentation(Number.NaN), { title: undefined, icon: "idea" })
})

test("positive infinity keeps the icon fallback and has no title", () => {
  assert.deepEqual(resultTrackPresentation(Number.POSITIVE_INFINITY), { title: undefined, icon: "idea" })
})