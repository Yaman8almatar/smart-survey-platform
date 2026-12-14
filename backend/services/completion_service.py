from django.utils import timezone

from repositories.draft_repository import DraftRepository
from repositories.quality_repository import QualityRepository
from repositories.question_repository import QuestionRepository
from repositories.response_repository import ResponseRepository
from repositories.survey_repository import SurveyRepository
from services import completion_rules, disclosure
from services.presentation_order import respondent_order
from services.survey_access import ensure_survey_owner


class CompletionService:
    """FR-18: how many respondents started, submitted, are in progress and stopped, and on
    which question those who stopped left; computed from drafts, responses and evidence.

    Below the P-20 threshold only the locked state leaves, and no draft or question is read.
    """

    def __init__(
        self,
        survey_repository=None,
        response_repository=None,
        draft_repository=None,
        question_repository=None,
        quality_repository=None,
    ):
        """Wire the repositories of the survey, responses, drafts, questions and evidence."""
        self.survey_repository = survey_repository or SurveyRepository()
        self.response_repository = response_repository or ResponseRepository()
        self.draft_repository = draft_repository or DraftRepository()
        self.question_repository = question_repository or QuestionRepository()
        self.quality_repository = quality_repository or QualityRepository()

    def get_completion(self, provider_user, survey_id, now=None):
        """Return the completion figures of an owned survey, or the locked state (P-20)."""
        survey = ensure_survey_owner(self.survey_repository, provider_user, survey_id)

        # Every submitted response counts, excluded ones too, so an exclusion never locks again.
        response_count = self.response_repository.count_submitted_for_survey(survey_id)
        if not disclosure.results_open(response_count):
            return {"locked": True, "response_count": response_count}

        now = now or timezone.now()
        questions = sorted(
            self.question_repository.find_by_survey_id(survey_id),
            key=lambda question: (question.order_index, question.question_id),
        )
        responses = self.response_repository.find_completion_rows_by_survey_id(survey_id)
        drafts = self.draft_repository.find_completion_rows_by_survey_id(survey_id)
        active_times = self.quality_repository.find_valid_active_ms_by_survey_ids(
            [survey_id]
        ).get(survey_id, [])

        stored_order = [question.question_id for question in questions]
        in_progress = 0
        stopped_at = {}
        for draft in drafts:
            state = completion_rules.draft_state(draft["updated_at"], survey.status, now)
            if state == completion_rules.IN_PROGRESS:
                in_progress += 1
                continue
            order = stored_order
            if survey.shuffle_questions:
                # FR-16: the order this respondent saw, exactly as get_response_form builds it.
                order = [
                    question.question_id
                    for question in respondent_order(
                        questions,
                        lambda question: question.question_id,
                        survey.survey_id,
                        draft["respondent_id"],
                        "questions",
                    )
                ]
            reached = completion_rules.reached_question_ids(draft["timings"], draft["answers"])
            last = completion_rules.last_reached(order, reached)
            stopped_at[last] = stopped_at.get(last, 0) + 1

        elapsed = []
        for response in responses:
            if response["started_at"] is None:
                continue
            value = int(
                (response["submitted_at"] - response["started_at"]).total_seconds() * 1000
            )
            if value >= 0:
                elapsed.append(value)

        submitted = len(responses)
        stopped = sum(stopped_at.values())
        started = submitted + len(drafts)

        def stopped_row(position, question):
            count = stopped_at.get(question.question_id if question else None, 0)
            return {
                "position": position,
                "question_text": question.question_text if question else None,
                "is_attention_check": question.is_attention_check if question else False,
                "count": count,
                "share": completion_rules.percent(count, stopped),
            }

        return {
            "locked": False,
            "started": started,
            "submitted": submitted,
            "in_progress": in_progress,
            "stopped": stopped,
            "rate": completion_rules.percent(submitted, started),
            "active_median_ms": completion_rules.median_ms(active_times),
            "active_count": len(active_times),
            "elapsed_median_ms": completion_rules.median_ms(elapsed),
            "elapsed_count": len(elapsed),
            "older_count": sum(1 for response in responses if response["started_at"] is None),
            "excluded_count": sum(1 for response in responses if response["is_excluded"]),
            "shuffled": survey.shuffle_questions,
            "stopped_rows": [stopped_row(None, None)]
            + [
                stopped_row(position, question)
                for position, question in enumerate(questions, start=1)
            ],
        }
