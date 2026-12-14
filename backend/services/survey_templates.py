"""The built-in survey templates a provider can start a new draft from (FR-19)."""

from core.enums import QuestionType

TEMPLATES = (
    {
        "key": "course-feedback",
        "title": "Course evaluation",
        "description": "Feedback on one course from its students.",
        "questions": (
            {
                "text": "How many of the lectures did you attend?",
                "type": QuestionType.MULTIPLE_CHOICE,
                "required": True,
                "options": ("Almost all", "About half", "Few"),
            },
            {
                "text": "The course content was clear.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "The instructor explained the material well.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "The workload was reasonable.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "Would you recommend this course to other students?",
                "type": QuestionType.MULTIPLE_CHOICE,
                "required": True,
                "options": ("Yes", "No", "Not sure"),
            },
            {
                "text": "What would improve this course?",
                "type": QuestionType.OPEN_TEXT,
                "required": False,
            },
        ),
    },
    {
        "key": "service-satisfaction",
        "title": "Service satisfaction",
        "description": "How satisfied customers are with a service.",
        "questions": (
            {
                "text": "How satisfied are you with the service overall?",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "The service was fast.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "The staff were helpful.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "How did you hear about the service?",
                "type": QuestionType.MULTIPLE_CHOICE,
                "required": True,
                "options": ("Friends or family", "Social media", "Advertising", "Other"),
            },
            {
                "text": "What should we change first?",
                "type": QuestionType.OPEN_TEXT,
                "required": False,
            },
        ),
    },
    {
        "key": "event-feedback",
        "title": "Event feedback",
        "description": "Feedback from people who attended an event.",
        "questions": (
            {
                "text": "Which parts of the event did you attend?",
                "type": QuestionType.MULTI_SELECT,
                "required": True,
                "options": ("Opening talk", "Workshops", "Panel discussion", "Networking"),
            },
            {
                "text": "The event was well organised.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "The event was worth my time.",
                "type": QuestionType.RATING_SCALE,
                "required": True,
            },
            {
                "text": "What did you like most, and what should change next time?",
                "type": QuestionType.OPEN_TEXT,
                "required": False,
            },
        ),
    },
)
