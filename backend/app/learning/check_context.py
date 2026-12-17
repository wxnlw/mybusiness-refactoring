from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class SubmissionCheck:
    user_id: UUID
    attempt_id: UUID
    check_id: UUID
