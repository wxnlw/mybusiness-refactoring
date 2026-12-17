from app.audience import Audience

INDUSTRY_MATCH_SCORE = 8
STAGE_MATCH_SCORE = 6
AUDIENCE_MATCH_SCORE = 4
MIN_REQUEST_TERM_LENGTH = 4
MAX_REQUEST_MATCH_SCORE = 6

CATEGORY_TERMS = {
    Audience.STUDENT.value: ("student", "education", "campus", "university", "студент", "обуч"),
    Audience.SELF_EMPLOYED.value: (
        "self-employed", "freelance", "services", "мастер", "услуг", "фриланс"
    ),
    Audience.STARTUP.value: ("startup", "mvp", "product", "продукт", "стартап", "технолог"),
}
