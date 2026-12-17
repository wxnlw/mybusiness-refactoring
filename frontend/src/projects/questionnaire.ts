import type { Audience } from "../components/AudienceSelect/AudienceSelect"

export const questionnaireFields = [
  { key: "title", label: "Название проекта", placeholder: "Например, Кофе между парами" },
  { key: "industry", label: "Отрасль", placeholder: "Например, образование" },
  { key: "stage", label: "Стадия проекта", placeholder: "Идея, проверка, первые продажи" },
  {
    key: "audience",
    label: "Целевая аудитория",
    placeholder: "Для кого ваш продукт или услуга?",
    multiline: true,
  },
  { key: "problem", label: "Проблема", placeholder: "Какую проблему решает проект?", multiline: true },
  {
    key: "solution_benefit",
    label: "Польза решения",
    placeholder: "Какую пользу получит аудитория?",
    multiline: true,
  },
  {
    key: "mentor_request",
    label: "Запрос наставнику",
    placeholder: "Чем может помочь наставник?",
    multiline: true,
  },
] as const

export type QuestionnaireTextField = typeof questionnaireFields[number]["key"]
export type QuestionnaireField = typeof questionnaireFields[number] & { multiline?: boolean }
export type ProjectQuestionnaire = Record<QuestionnaireTextField, string | null> & {
  project_audience: Audience
}

type QuestionnaireSource = Record<QuestionnaireTextField, string | null> & {
  project_audience: Audience | null
}

export function projectQuestionnaire(source: ProjectQuestionnaire): ProjectQuestionnaire {
  const text = Object.fromEntries(
    questionnaireFields.map(({ key }) => [key, source[key]]),
  ) as Record<QuestionnaireTextField, string | null>
  return { ...text, project_audience: source.project_audience }
}

export function questionnaireForm(
  audience: Audience,
  source?: QuestionnaireSource,
): ProjectQuestionnaire {
  const text = Object.fromEntries(
    questionnaireFields.map(({ key }) => [key, source?.[key] ?? ""]),
  ) as Record<QuestionnaireTextField, string>
  return { ...text, project_audience: source?.project_audience ?? audience }
}

export function isQuestionnaireComplete(
  source: Record<QuestionnaireTextField, string | null>,
  requireTrim: boolean,
): boolean {
  return questionnaireFields.every(({ key }) => Boolean(requireTrim ? source[key]?.trim() : source[key]))
}
