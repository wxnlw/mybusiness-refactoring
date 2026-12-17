import type { ProjectOut, ProjectStatus } from "../api/projects"

type StatusPresentation = {
  label: string
  detail: string
  button: string
  suffix: string
}

const presentations: Record<ProjectStatus, StatusPresentation> = {
  draft: {
    label: "Черновик",
    detail: "Дополнить анкету",
    button: "Дополнить анкету",
    suffix: "/brief",
  },
  waiting_mentor: {
    label: "Ожидает наставника",
    detail: "Заявки наставникам",
    button: "Открыть",
    suffix: "/mentors",
  },
  accompaniment: {
    label: "Сопровождение",
    detail: "Открыть план проекта",
    button: "Открыть",
    suffix: "",
  },
  archived: {
    label: "В архиве",
    detail: "Открыть план проекта",
    button: "Открыть",
    suffix: "",
  },
}

export function projectPresentation(project: Pick<ProjectOut, "id" | "status">) {
  const view = Object.hasOwn(presentations, project.status)
    ? presentations[project.status]
    : presentations.accompaniment
  return {
    label: view.label,
    detail: view.detail,
    button: view.button,
    path: `/projects/${project.id}${view.suffix}`,
  }
}
