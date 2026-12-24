export type ResultTrackIcon = "idea" | "mvp" | "sales"

const resultTracks: ReadonlyArray<{ title: string, icon: ResultTrackIcon }> = [
  { title: "Проверка идеи", icon: "idea" },
  { title: "Запуск MVP", icon: "mvp" },
  { title: "Первые продажи", icon: "sales" },
]

export const resultTrackCount = resultTracks.length

export function resultTrackPresentation(index: number) {
  const track = resultTracks[index]
  return { title: track?.title, icon: track?.icon ?? "idea" }
}
