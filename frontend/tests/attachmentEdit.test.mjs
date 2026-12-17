import assert from "node:assert/strict"
import test from "node:test"
import { AttachmentEdit, attachmentSignature } from "../src/accompaniment/attachmentEdit.ts"

const file = new File(["abc"], "report.pdf", { lastModified: 123 })

test("no edit keeps the stored attachment in the request signature", () => {
  assert.equal(attachmentSignature("answer", null), "answer\u0000keep")
})

test("replacement displays the selected file name", () => {
  assert.equal(AttachmentEdit.replace(file).displayName(), "report.pdf")
})

test("removal hides the stored file name", () => {
  assert.equal(AttachmentEdit.remove().displayName(), undefined)
})

test("unsaved replacement sends the selected file", () => {
  assert.deepEqual(AttachmentEdit.replace(file).submissionAction(), { action: "replace", file })
})

test("unsaved removal sends remove", () => {
  assert.deepEqual(AttachmentEdit.remove().submissionAction(), { action: "remove" })
})

test("saved replacement sends keep to avoid uploading twice", () => {
  const edit = AttachmentEdit.replace(file).markSaved()
  assert.deepEqual(edit.submissionAction(), { action: "keep" })
  assert.equal(edit.displayName(), file.name)
})

test("saved removal sends keep", () => {
  assert.deepEqual(AttachmentEdit.remove().markSaved().submissionAction(), { action: "keep" })
})

test("marking an edit saved leaves the original pending", () => {
  const edit = AttachmentEdit.replace(file)
  const saved = edit.markSaved()
  assert.notStrictEqual(saved, edit)
  assert.deepEqual(edit.submissionAction(), { action: "replace", file })
})

test("replacement signature includes answer and file metadata", () => {
  assert.equal(attachmentSignature("answer", AttachmentEdit.replace(file)), "answer\u0000report.pdf:3:123")
})

test("saving does not change the replacement signature", () => {
  const edit = AttachmentEdit.replace(file)
  assert.equal(attachmentSignature("answer", edit), attachmentSignature("answer", edit.markSaved()))
})

test("removal and unchanged attachment have different signatures", () => {
  assert.equal(attachmentSignature("answer", AttachmentEdit.remove()), "answer\u0000remove")
  assert.notEqual(attachmentSignature("answer", AttachmentEdit.remove()), attachmentSignature("answer", null))
})

test("changing answer or file metadata changes the signature", () => {
  const edit = AttachmentEdit.replace(file)
  const changed = new File(["abc"], "report.pdf", { lastModified: 124 })
  assert.notEqual(attachmentSignature("answer", edit), attachmentSignature("other", edit))
  assert.notEqual(attachmentSignature("answer", edit), attachmentSignature("answer", AttachmentEdit.replace(changed)))
})

test("different file sizes and names produce distinct signatures", () => {
  const signature = attachmentSignature("", AttachmentEdit.replace(file))
  assert.notEqual(signature, attachmentSignature("", AttachmentEdit.replace(new File(["abcd"], "report.pdf", { lastModified: 123 }))))
  assert.notEqual(signature, attachmentSignature("", AttachmentEdit.replace(new File(["abc"], "other.pdf", { lastModified: 123 }))))
})
