export type AttachmentAction =
  | { action: "keep" | "remove", file?: undefined }
  | { action: "replace", file: File }

// An absent edit leaves the stored attachment unchanged.
export class AttachmentEdit {
  readonly file: File | null
  private readonly saved: boolean

  private constructor(file: File | null, saved: boolean) {
    this.file = file
    this.saved = saved
  }

  static replace(file: File): AttachmentEdit {
    return new AttachmentEdit(file, false)
  }

  static remove(): AttachmentEdit {
    return new AttachmentEdit(null, false)
  }

  markSaved(): AttachmentEdit {
    return new AttachmentEdit(this.file, true)
  }

  displayName(): string | undefined {
    return this.file?.name
  }

  signature(answer: string): string {
    const attachment = this.file
      ? `${this.file.name}:${this.file.size}:${this.file.lastModified}`
      : "remove"
    return `${answer}\u0000${attachment}`
  }

  submissionAction(): AttachmentAction {
    if (this.saved) return { action: "keep" }
    return this.file ? { action: "replace", file: this.file } : { action: "remove" }
  }
}

export function attachmentSignature(answer: string, edit: AttachmentEdit | null): string {
  return edit ? edit.signature(answer) : `${answer}\u0000keep`
}
