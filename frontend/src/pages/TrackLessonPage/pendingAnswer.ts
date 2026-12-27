import type { LearningAnswer } from "../../api/learning"

type AnswerStorage = Pick<Storage, "getItem" | "setItem" | "removeItem">

export class PendingAnswer {
  readonly id: string
  private readonly storage: AnswerStorage
  private readonly key: string

  private constructor(storage: AnswerStorage, key: string, id: string) {
    this.storage = storage
    this.key = key
    this.id = id
  }

  static begin(
    storage: AnswerStorage,
    userId: string | undefined,
    stepId: string,
    answer: LearningAnswer,
    createId: () => string,
  ): PendingAnswer {
    const key = `learning-request:${userId}:${stepId}`
    const serialized = JSON.stringify(answer)
    const existing = storage.getItem(key)
    const id = existing && serialized === storage.getItem(key + ":answer")
      ? existing
      : stepId + ":" + createId()
    storage.setItem(key, id)
    storage.setItem(key + ":answer", serialized)
    return new PendingAnswer(storage, key, id)
  }

  clear() {
    this.storage.removeItem(this.key)
    this.storage.removeItem(this.key + ":answer")
  }
}
