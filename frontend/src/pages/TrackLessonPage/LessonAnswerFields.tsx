import CustomSelect from "../../components/CustomSelect/CustomSelect"
import type { LearningAnswer, LearningStep } from "../../api/learning"
import styles from "./TrackLessonPage.module.css"

export default function LessonAnswerFields({ step, answer, disabled, onAnswerChange }: {
  step: Pick<LearningStep, "type" | "options">
  answer: LearningAnswer
  disabled: boolean
  onAnswerChange: (answer: LearningAnswer) => void
}) {
  const written = step.type === "written" || step.type === "final"

  return (
    <>
      {written && (
        <textarea
          className={styles.textarea}
          aria-label="Ваш ответ"
          value={typeof answer === "string" ? answer : ""}
          readOnly={disabled}
          onChange={(event) => onAnswerChange(event.target.value)}
        />
      )}
      {step.type === "choice" && (
        <div className={styles.optionsList} role="group" aria-label="Варианты ответа">
          {step.options?.choices?.map((option) => (
            <button
              key={option.id}
              type="button"
              className={styles.optionBtn}
              disabled={disabled}
              aria-pressed={answer === option.id}
              onClick={() => onAnswerChange(option.id)}
            >
              <span className={styles.choiceMark} aria-hidden="true" />
              {option.text}
            </button>
          ))}
        </div>
      )}
      {step.type === "matching" && step.options?.left && step.options.right && (
        <div className={styles.optionsList}>
          {step.options.left.map((item) => (
            <CustomSelect
              key={item.id}
              label={item.text}
              placeholder="Выберите соответствие"
              value={typeof answer === "object" ? (answer[item.id] ?? "") : ""}
              options={
                step.options?.right?.map((option) => ({ id: option.id, label: option.text })) ?? []
              }
              disabled={disabled}
              onChange={(value) => {
                const next = { ...(typeof answer === "object" ? answer : {}) }
                for (const key of Object.keys(next)) if (next[key] === value) delete next[key]
                next[item.id] = value
                onAnswerChange(next)
              }}
            />
          ))}
        </div>
      )}
    </>
  )
}
