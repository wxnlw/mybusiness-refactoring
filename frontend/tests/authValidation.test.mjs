import assert from "node:assert/strict"
import test from "node:test"
import {
  isValidEmail,
  isValidName,
  isValidPassword,
  validateAuthForm,
} from "../src/auth/validation.ts"

const valid = { firstName: "Анна", lastName: "Иванова", email: "anna@example.com", password: "pass1234" }
const messages = {
  first_name: "Введите имя: буквы, пробел, дефис или апостроф",
  last_name: "Введите фамилию: буквы, пробел, дефис или апостроф",
  email: "Введите корректный адрес почты",
  password: "Введите не менее 8 символов, включая букву и цифру",
}

for (const name of ["Анна", " Jean-Luc ", "O’Connor", "Д'Артаньян", "李 小", "A\u0301"]) {
  test(`accepts name ${name}`, () => assert.equal(isValidName(name), true))
}
for (const name of ["", "  ", "123", "\u0301", "Anna2", "A--B", "A\tB", "A.B"]) {
  test(`rejects name ${JSON.stringify(name)}`, () => assert.equal(isValidName(name), false))
}
test("name length is measured after trimming", () => {
  assert.equal(isValidName(" " + "я".repeat(100) + " "), true)
  assert.equal(isValidName("я".repeat(101)), false)
})

for (const email of [" a@example.com ", "a.b+tag@example.co.uk", "!#$%&'*+/=?^_\u0060{|}~-@a.b", "a@a-b.example"]) {
  test(`accepts email ${email}`, () => assert.equal(isValidEmail(email, false), true))
}
for (const email of ["", "a", "a@localhost", ".a@example.com", "a..b@example.com", "a@-example.com", "a@x-.com", "а@example.com", "a@b@c.com"]) {
  test(`rejects email ${email}`, () => assert.equal(isValidEmail(email, false), false))
}
test("email local part and domain label boundaries", () => {
  assert.equal(isValidEmail("a".repeat(64) + "@example.com", false), true)
  assert.equal(isValidEmail("a".repeat(65) + "@example.com", false), false)
  assert.equal(isValidEmail("a@" + "b".repeat(63) + ".com", false), true)
  assert.equal(isValidEmail("a@" + "b".repeat(64) + ".com", false), false)
})
test("simplified email checks only nonblank and total length", () => {
  assert.equal(isValidEmail("not an email", true), true)
  assert.equal(isValidEmail(" " + "x".repeat(254) + " ", true), true)
  assert.equal(isValidEmail("x".repeat(255), true), false)
  assert.equal(isValidEmail("  ", true), false)
})

for (const [password, accepted] of [
  ["abc1234", false], ["abc12345", true], ["abcdefgh", false],
  ["12345678", false], ["пароль12", true], ["abc１２３４５", false],
  ["a1" + " ".repeat(254), true], ["a1" + " ".repeat(255), false],
]) {
  test(`registration password ${JSON.stringify(password.slice(0, 12))} length ${password.length}`, () => {
    assert.equal(isValidPassword(password, "register", false), accepted)
  })
}
test("login and simplified registration accept short nonblank passwords", () => {
  assert.equal(isValidPassword("x", "login", false), true)
  assert.equal(isValidPassword("x", "register", true), true)
  assert.equal(isValidPassword("  ", "login", false), false)
  assert.equal(isValidPassword("x".repeat(257), "register", true), false)
})

test("registration reports errors in the original field order", () => {
  const errors = validateAuthForm({ firstName: "", lastName: "", email: "", password: "" }, "register", false)
  assert.deepEqual(errors, messages)
  assert.deepEqual(Object.keys(errors), ["first_name", "last_name", "email", "password"])
})
test("login ignores names and uses the short password message", () => {
  assert.deepEqual(validateAuthForm({ ...valid, firstName: "", lastName: "", password: "" }, "login", false), {
    password: "Введите пароль длиной не более 256 символов",
  })
})
test("simplified registration ignores names and uses simplified messages", () => {
  assert.deepEqual(validateAuthForm({ firstName: "123", lastName: "", email: "", password: "" }, "register", true), {
    email: "Введите почту",
    password: "Введите пароль длиной не более 256 символов",
  })
  assert.deepEqual(validateAuthForm({ firstName: "", lastName: "", email: "x", password: "x" }, "register", true), {})
})
for (const mode of ["login", "register"]) {
  for (const simplified of [false, true]) {
    test(`valid form passes in ${mode}, simplified=${simplified}`, () => {
      assert.deepEqual(validateAuthForm(valid, mode, simplified), {})
    })
  }
}
