import json
from typing import TypeVar

from pydantic import BaseModel

Result = TypeVar("Result", bound=BaseModel)


class DemoResponder:
    """Provide deterministic responses for local walkthroughs."""

    @classmethod
    def respond(cls, data: str, result_type: type[Result]) -> Result:
        payload = json.loads(data)
        handlers = {
            "FreeScores": cls.free_scores,
            "CheckDecision": cls.check_decision,
            "Hint": cls.hint,
            "Recommendations": cls.recommendations,
            "ProjectPrefill": cls.project_prefill,
        }
        handler = handlers.get(result_type.__name__)
        values = handler(payload) if handler else {}
        return result_type.model_validate(values)

    @staticmethod
    def free_scores(payload: list) -> dict:
        return {"scores": {item["id"]: bool(str(item["answer"]).strip()) for item in payload}}

    @staticmethod
    def check_decision(payload: dict) -> dict:
        answer = str(payload.get("answer", "")).strip()
        return {
            "accepted": len(answer) >= 20,
            "remarks": []
            if len(answer) >= 20
            else ["Добавьте конкретику и поясните, что именно вы проверили."],
        }

    @staticmethod
    def hint(_payload: dict) -> dict:
        return {"hint": "Уточните, кто столкнулся с проблемой и какой факт поможет её проверить."}

    @staticmethod
    def recommendations(payload: dict) -> dict:
        return {
            "recommendations": [
                {
                    "mentor_id": item["mentor_id"],
                    "reason": "Профиль наставника подходит для обсуждения аудитории и первых проверок.",
                }
                for item in payload.get("mentors", [])[:3]
            ]
        }

    @staticmethod
    def project_prefill(payload: dict) -> dict:
        answer = str(payload.get("answer", ""))
        return {
            "title": "Идея из итогового задания",
            "industry": None,
            "stage": None,
            "audience": answer[:200] or None,
            "problem": None,
            "solution_benefit": None,
            "mentor_request": None,
        }
