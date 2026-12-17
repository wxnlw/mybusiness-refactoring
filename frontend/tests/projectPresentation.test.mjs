import assert from "node:assert/strict"
import test from "node:test"
import { projectPresentation } from "../src/projects/presentation.ts"

test("draft card continues the questionnaire", () => {
  assert.deepEqual(projectPresentation({ id: "one", status: "draft" }), {
    label: "Черновик", detail: "Дополнить анкету", button: "Дополнить анкету", path: "/projects/one/brief",
  })
})

test("waiting card opens mentor applications", () => {
  assert.deepEqual(projectPresentation({ id: "one", status: "waiting_mentor" }), {
    label: "Ожидает наставника", detail: "Заявки наставникам", button: "Открыть", path: "/projects/one/mentors",
  })
})

test("accompaniment card opens the project plan", () => {
  assert.deepEqual(projectPresentation({ id: "one", status: "accompaniment" }), {
    label: "Сопровождение", detail: "Открыть план проекта", button: "Открыть", path: "/projects/one",
  })
})

test("archived card preserves its label and project path", () => {
  assert.deepEqual(projectPresentation({ id: "one", status: "archived" }), {
    label: "В архиве", detail: "Открыть план проекта", button: "Открыть", path: "/projects/one",
  })
})

test("route uses the current project id without changing other presentation", () => {
  const first = projectPresentation({ id: "one", status: "draft" })
  const second = projectPresentation({ id: "two", status: "draft" })
  assert.deepEqual(second, { ...first, path: "/projects/two/brief" })
})

test("reading a frozen project does not modify its fields", () => {
  const source = Object.freeze({ id: "one", status: "draft", title: "Project" })
  projectPresentation(source)
  assert.deepEqual(source, { id: "one", status: "draft", title: "Project" })
})

test("an unknown server status retains the original accompaniment fallback", () => {
  assert.deepEqual(
    projectPresentation({ id: "one", status: "future_status" }),
    projectPresentation({ id: "one", status: "accompaniment" }),
  )
})

test("an inherited object property is not mistaken for a status", () => {
  assert.deepEqual(
    projectPresentation({ id: "one", status: "__proto__" }),
    projectPresentation({ id: "one", status: "accompaniment" }),
  )
})
