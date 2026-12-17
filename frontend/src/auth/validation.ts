export type AuthMode = "register" | "login"
export type AuthField = "first_name" | "last_name" | "email" | "password"
export type FieldErrors = Partial<Record<AuthField, string>>
export type AuthForm = { firstName: string, lastName: string, email: string, password: string }

const emailPattern =
  /^[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$/u
const namePattern = /^[\p{L}\p{M}]+(?:[- '’][\p{L}\p{M}]+)*$/u

export function isValidName(value: string): boolean {
  const name = value.trim()
  return Boolean(name && name.length <= 100 && namePattern.test(name) && /[\p{L}]/u.test(name))
}

export function isValidEmail(value: string, simplified: boolean): boolean {
  const email = value.trim()
  const [localPart = "", domain = ""] = email.split("@")
  return Boolean(
    email &&
    email.length <= 254 &&
    (simplified || (
      localPart.length <= 64 &&
      !domain.split(".").some((part) => part.length > 63) &&
      emailPattern.test(email)
    )),
  )
}

export function isValidPassword(password: string, mode: AuthMode, simplified: boolean): boolean {
  const requiresLongPassword = mode === "register" && !simplified
  return Boolean(
    password.trim() &&
    password.length <= 256 &&
    (!requiresLongPassword || (password.length >= 8 && /\p{L}/u.test(password) && /[0-9]/.test(password))),
  )
}

export function validateAuthForm(form: AuthForm, mode: AuthMode, simplified: boolean): FieldErrors {
  const errors: FieldErrors = {}
  if (mode === "register" && !simplified) {
    if (!isValidName(form.firstName)) errors.first_name = "Введите имя: буквы, пробел, дефис или апостроф"
    if (!isValidName(form.lastName)) errors.last_name = "Введите фамилию: буквы, пробел, дефис или апостроф"
  }
  if (!isValidEmail(form.email, simplified))
    errors.email = simplified ? "Введите почту" : "Введите корректный адрес почты"
  if (!isValidPassword(form.password, mode, simplified))
    errors.password = mode === "register" && !simplified
      ? "Введите не менее 8 символов, включая букву и цифру"
      : "Введите пароль длиной не более 256 символов"
  return errors
}
