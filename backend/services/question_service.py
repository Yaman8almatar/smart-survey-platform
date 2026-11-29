from django.db import transaction

from apps.core.models import Question, QuestionOption
from core.enums import QUESTION_TYPE_LABELS, QuestionType, UserType
from core.exceptions import (
    NotEditable,
    QuestionNotFound,
    SurveyNotFound,
    UnauthorizedAction,
    ValidationError,
)
from repositories.question_repository import QuestionRepository
from repositories.survey_repository import SurveyRepository
from services.presentation_order import respondent_order
from services.response_service import ResponseService


class QuestionService:
    """Handles Question management for provider-owned draft surveys."""

    RATING_VALUES = [1, 2, 3, 4, 5]
    MAX_ATTENTION_CHECKS = 2
    ATTENTION_TYPES = {QuestionType.MULTIPLE_CHOICE, QuestionType.RATING_SCALE}
    # FR-17: both choice types carry options; only multiple choice can be an attention check.
    OPTION_TYPES = {QuestionType.MULTIPLE_CHOICE, QuestionType.MULTI_SELECT}
    OPTIONS_NOT_ALLOWED = (
        "Options are only allowed for multiple-choice and multiple-answer questions."
    )

    def __init__(
        self,
        survey_repository=None,
        question_repository=None,
        response_service=None,
    ):
        """Wire repositories and services used by question workflows."""
        self.survey_repository = survey_repository or SurveyRepository()
        self.question_repository = question_repository or QuestionRepository()
        # One eligibility verdict (A-50): the form opens only when a submit would be accepted.
        self.response_service = response_service or ResponseService()

    def add_question(
        self,
        provider_user,
        survey_id,
        text,
        question_type,
        is_required,
        order_index,
    ):
        """Add a question to an owned draft survey."""
        survey = self._get_owned_draft_survey(provider_user, survey_id)
        self._validate_question_data(text, order_index)

        question = Question(
            survey=survey,
            question_text=text,
            question_type=question_type,
            is_required=is_required,
            order_index=order_index,
        )
        return self.question_repository.save(question)

    def add_question_with_options(
        self,
        provider_user,
        survey_id,
        text,
        question_type,
        is_required,
        order_index,
        options=None,
        is_attention_check=False,
        expected_option_index=None,
        expected_rating=None,
    ):
        """Create a survey question and persist its options when the type has options.

        An attention check (FR-04, P-03) names its expected answer: the position of an option
        in options (ids do not exist yet) or a rating from 1 to 5.
        """
        normalized_options = self._normalize_options(options)
        if is_attention_check:
            # An attention check that may be skipped measures nothing.
            is_required = True

        with transaction.atomic():
            # Keep question, options and expected answer in one save workflow.
            question = self.add_question(
                provider_user,
                survey_id,
                text,
                question_type,
                is_required,
                order_index,
            )
            self._validate_attention_check(
                question,
                is_attention_check,
                expected_option_index,
                expected_rating,
                normalized_options,
            )

            saved_options = []
            if question.question_type in self.OPTION_TYPES:
                saved_options = self.add_question_options(
                    provider_user,
                    question.question_id,
                    normalized_options,
                )
            elif normalized_options:
                raise ValidationError(self.OPTIONS_NOT_ALLOWED)

            if is_attention_check:
                question.is_attention_check = True
                if question.question_type == QuestionType.MULTIPLE_CHOICE:
                    question.expected_option = saved_options[expected_option_index]
                else:
                    question.expected_rating = expected_rating
                self.question_repository.update(question)

            return question

    def add_question_options(self, provider_user, question_id, options):
        """Add options to an owned draft multiple-choice or multiple-answer question."""
        question = self._get_question_for_owned_draft_survey(provider_user, question_id)

        if question.question_type not in self.OPTION_TYPES:
            raise ValidationError(self.OPTIONS_NOT_ALLOWED)

        self._validate_options(options)

        saved_options = []
        with transaction.atomic():
            # All options of a question are stored together or not at all.
            for index, option_text in enumerate(options):
                option = QuestionOption(
                    question=question,
                    option_text=option_text,
                    order_index=index,
                )
                saved_options.append(self.question_repository.save_option(option))
        return saved_options

    def update_question(self, provider_user, question_id, text, is_required, order_index):
        """Update an owned draft survey question."""
        question = self._get_question_for_owned_draft_survey(provider_user, question_id)
        self._validate_question_data(text, order_index)

        question.question_text = text
        # An attention check stays required (P-03).
        question.is_required = True if question.is_attention_check else is_required
        question.order_index = order_index
        return self.question_repository.update(question)

    def delete_question(self, provider_user, question_id):
        """Delete an owned draft survey question."""
        question = self._get_question_for_owned_draft_survey(provider_user, question_id)
        return self.question_repository.delete(question.question_id)

    def move_question(self, provider_user, question_id, direction):
        """Swap an owned draft question with its neighbour and renumber the survey (FR-17).

        Moving the first question up or the last one down changes nothing.
        """
        question = self._get_question_for_owned_draft_survey(provider_user, question_id)
        if direction not in ("up", "down"):
            raise ValidationError("Direction must be up or down.")

        with transaction.atomic():
            # Every order_index is rewritten together, so equal values become a clean 0, 1, 2...
            questions = sorted(
                self.question_repository.lock_by_survey_id(question.survey_id),
                key=lambda item: (item.order_index, item.question_id),
            )
            position = next(
                index
                for index, item in enumerate(questions)
                if item.question_id == question.question_id
            )
            neighbour = position - 1 if direction == "up" else position + 1
            if not 0 <= neighbour < len(questions):
                return question
            questions[position], questions[neighbour] = questions[neighbour], questions[position]
            self.question_repository.renumber(questions)
        return question

    def get_response_form_questions(self, respondent_user, survey_id):
        """Return ordered question and option data for an eligible respondent."""
        return self.get_response_form(respondent_user, survey_id)["questions"]

    def get_response_form(self, respondent_user, survey_id):
        """Return the survey and its ordered questions for an eligible respondent."""
        survey = self.response_service.ensure_can_answer(respondent_user, survey_id)

        questions = sorted(
            self.question_repository.find_by_survey_id_with_options(survey_id),
            key=lambda question: (question.order_index, question.question_id),
        )
        # FR-16: the respondent's own fixed order; the provider's pages keep the stored one.
        if survey.shuffle_questions:
            questions = respondent_order(
                questions,
                lambda question: question.question_id,
                survey.survey_id,
                respondent_user.user_id,
                "questions",
            )

        rows = []
        for position, question in enumerate(questions):
            options = self._get_options_for_question(question)
            # Rating scales and open text keep their order; only choices are shuffled.
            if survey.shuffle_options and question.question_type in self.OPTION_TYPES:
                options = respondent_order(
                    options,
                    lambda option: option.option_id,
                    survey.survey_id,
                    respondent_user.user_id,
                    f"options:{question.question_id}",
                )
            row = self._response_form_question(question, options)
            if survey.shuffle_questions:
                # The app sorts by order_index, so it carries the position in the shuffled order.
                row["order_index"] = position
            rows.append(row)
        return {"survey": survey, "questions": rows}

    def get_survey_question_rows(self, provider_user, survey_id):
        """Return ordered survey questions and options for the management page."""
        self._get_owned_survey(provider_user, survey_id)
        return self._question_rows(survey_id)

    def get_review_question_rows(self, admin_user, survey_id):
        """Return the management page's question rows for an admin reviewing the survey."""
        if admin_user.user_type != UserType.ADMIN:
            raise UnauthorizedAction("Only admins can perform this action.")
        return self._question_rows(survey_id)

    def _question_rows(self, survey_id):
        """Return ordered question rows with their options, in the stored order."""
        questions = sorted(
            self.question_repository.find_by_survey_id_with_options(survey_id),
            key=lambda question: (question.order_index, question.question_id),
        )
        return [self._survey_question_row(question) for question in questions]

    def _get_question_for_owned_draft_survey(self, provider_user, question_id):
        """Return a question after provider ownership and draft status checks."""
        self._ensure_service_provider(provider_user)

        question = self.question_repository.find_by_id(question_id)
        if question is None:
            raise QuestionNotFound("Question not found.")

        self._ensure_owner(provider_user, question.survey)
        self._ensure_draft_survey(question.survey)
        return question

    def _get_owned_draft_survey(self, provider_user, survey_id):
        """Return an owned survey only when questions are still editable."""
        survey = self._get_owned_survey(provider_user, survey_id)
        self._ensure_draft_survey(survey)
        return survey

    def _get_owned_survey(self, provider_user, survey_id):
        """Return a survey after provider ownership validation."""
        self._ensure_service_provider(provider_user)

        survey = self.survey_repository.find_by_id(survey_id)
        if survey is None:
            raise SurveyNotFound("Survey not found.")

        self._ensure_owner(provider_user, survey)
        return survey

    def _ensure_service_provider(self, user):
        """Ensure only service providers can manage questions."""
        if user.user_type != UserType.SERVICE_PROVIDER:
            raise UnauthorizedAction("Only service providers can manage questions.")

    def _ensure_owner(self, provider_user, survey):
        """Ensure the provider owns the survey being changed."""
        if survey.provider_id != provider_user.user_id:
            raise UnauthorizedAction("Only the survey owner can manage questions.")

    def _ensure_draft_survey(self, survey):
        """Ensure questions are changed only before survey publication."""
        if not survey.can_edit():
            raise NotEditable("Questions can only be managed for draft surveys.")

    def _validate_attention_check(
        self,
        question,
        is_attention_check,
        expected_option_index,
        expected_rating,
        options,
    ):
        """Validate the attention-check flag and its expected answer (P-03)."""
        if not is_attention_check:
            if expected_option_index is not None or expected_rating is not None:
                raise ValidationError("Only an attention check has an expected answer.")
            return

        if question.question_type not in self.ATTENTION_TYPES:
            raise ValidationError(
                "Attention checks work on multiple-choice and rating questions."
            )
        # The new question is not flagged yet, so the count holds only the earlier ones.
        if (
            self.question_repository.count_attention_checks(question.survey_id)
            >= self.MAX_ATTENTION_CHECKS
        ):
            raise ValidationError("This survey already has 2 attention checks.")

        if question.question_type == QuestionType.MULTIPLE_CHOICE:
            # One option measures nothing, so the count is checked before the expected answer.
            if len(options) < 2:
                raise ValidationError("Add at least two options, then choose the expected one.")
            if expected_rating is not None or expected_option_index is None:
                raise ValidationError("Choose the expected answer.")
            if (
                type(expected_option_index) is not int
                or not 0 <= expected_option_index < len(options)
            ):
                raise ValidationError("The expected answer must be one of the options.")
        else:
            if expected_option_index is not None or expected_rating is None:
                raise ValidationError("Choose the expected answer.")
            if type(expected_rating) is not int or expected_rating not in self.RATING_VALUES:
                raise ValidationError("The expected rating must be from 1 to 5.")

    def _validate_question_data(self, text, order_index):
        """Validate common question text and ordering rules."""
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("Question text must not be empty.")

        if type(order_index) is not int or order_index < 0:
            raise ValidationError("Order index must be a non-negative integer.")

    def _normalize_options(self, options):
        """Normalize option input into a clean list of option labels."""
        if options is None:
            return []

        if isinstance(options, str):
            return [
                option.strip()
                for option in options.splitlines()
                if option.strip()
            ]

        normalized_options = []
        for option in options:
            if isinstance(option, str):
                option = option.strip()
                if option:
                    normalized_options.append(option)
            else:
                normalized_options.append(option)
        return normalized_options

    def _validate_options(self, options):
        """Validate required multiple-choice option text."""
        if not options:
            raise ValidationError("Multiple-choice questions require option text.")

        for option_text in options:
            if not isinstance(option_text, str) or not option_text.strip():
                raise ValidationError("Option text must not be blank.")

    def _get_options_for_question(self, question):
        """Return ordered options from prefetch cache or fallback to repository query."""
        if hasattr(question, "_prefetched_objects_cache") and "options" in question._prefetched_objects_cache:
            return sorted(
                question.options.all(),
                key=lambda option: (option.order_index, option.option_id),
            )
        return sorted(
            self.question_repository.find_options_by_question_id(question.question_id),
            key=lambda option: (option.order_index, option.option_id),
        )

    def _survey_question_row(self, question):
        """Build one provider-facing question row."""
        question_id = question.question_id
        options = self._get_options_for_question(question)
        return {
            "question_id": question_id,
            "question_text": question.question_text,
            "question_type": question.question_type,
            "is_required": question.is_required,
            "order_index": question.order_index,
            "options": [
                {
                    "option_id": option.option_id,
                    "option_text": option.option_text,
                    "order_index": option.order_index,
                }
                for option in options
            ],
            "id": question_id,
            "text": question.question_text,
            "type_label": QUESTION_TYPE_LABELS[question.question_type],
            "required_label": "Required" if question.is_required else "Optional",
            # The provider's page only; the respondent form never carries these (D-046 rule 4).
            "is_attention_check": question.is_attention_check,
            "expected_option_id": question.expected_option_id,
            "expected_answer_label": self._expected_answer_label(question, options),
        }

    def _expected_answer_label(self, question, options):
        """Return the expected option's text, the expected rating as text, or ""."""
        if not question.is_attention_check:
            return ""
        if question.expected_option_id is not None:
            for option in options:
                if option.option_id == question.expected_option_id:
                    return option.option_text
            return ""
        if question.expected_rating is not None:
            return str(question.expected_rating)
        return ""

    def _response_form_question(self, question, options):
        """Build one respondent-facing question with its options in the given order."""
        question_id = question.question_id
        return {
            "question_id": question_id,
            "question_text": question.question_text,
            "question_type": question.question_type,
            "is_required": question.is_required,
            "order_index": question.order_index,
            "options": [
                {
                    "option_id": option.option_id,
                    "option_text": option.option_text,
                    "order_index": option.order_index,
                    "id": option.option_id,
                    "text": option.option_text,
                }
                for option in options
            ],
            "id": question_id,
            "text": question.question_text,
            "type_label": QUESTION_TYPE_LABELS[question.question_type],
            "required_label": "Required" if question.is_required else "Optional",
            "is_open_text": question.question_type == QuestionType.OPEN_TEXT,
            "is_rating_scale": question.question_type == QuestionType.RATING_SCALE,
            "is_multiple_choice": question.question_type == QuestionType.MULTIPLE_CHOICE,
            "answer_name": f"answer_value_{question_id}",
            "rating_name": f"rating_value_{question_id}",
            "option_name": f"selected_option_id_{question_id}",
            "rating_values": self.RATING_VALUES,
        }
