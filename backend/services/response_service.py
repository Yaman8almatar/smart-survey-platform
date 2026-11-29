from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core.models import Answer, Response, ResponseDraft
from core.enums import QuestionType, SurveyStatus, UserType
from core.exceptions import (
    DraftNotFound,
    DuplicateResponse,
    NotEditable,
    QuestionNotFound,
    SurveyNotFound,
    UnauthorizedAction,
    ValidationError,
)
from repositories.draft_repository import DraftRepository
from repositories.profile_repository import ProfileRepository
from repositories.question_repository import QuestionRepository
from repositories.response_repository import ResponseRepository
from repositories.survey_repository import SurveyRepository
from services.analysis_service import AnalysisService
from services.quality_service import QualityService
from services.targeting_service import TargetingService


class ResponseService:
    """Handles Response submission, answer validation, and analysis queueing."""

    MIN_RATING = 1
    MAX_RATING = 5
    MAX_OPEN_TEXT_LENGTH = 2000

    def __init__(
        self,
        survey_repository=None,
        question_repository=None,
        response_repository=None,
        targeting_service=None,
        analysis_service=None,
        draft_repository=None,
        profile_repository=None,
        quality_service=None,
    ):
        """Wire repositories and services used by response submission workflows."""
        self.survey_repository = survey_repository or SurveyRepository()
        self.question_repository = question_repository or QuestionRepository()
        self.response_repository = response_repository or ResponseRepository()
        self.targeting_service = targeting_service or TargetingService()
        self.analysis_service = analysis_service or AnalysisService()
        self.draft_repository = draft_repository or DraftRepository()
        self.profile_repository = profile_repository or ProfileRepository()
        self.quality_service = quality_service or QualityService()

    def ensure_can_answer(self, respondent_user, survey_id):
        """Return the survey if this respondent may still answer it."""
        self._ensure_respondent(respondent_user)

        survey = self.survey_repository.find_by_id(survey_id)
        if survey is None:
            raise SurveyNotFound("Survey not found.")

        self._ensure_open(survey)

        if not self.targeting_service.match_respondent_to_survey(
            respondent_user,
            survey_id,
        ):
            raise UnauthorizedAction("Respondent is not eligible for this survey.")

        # Enforce the single-response rule before storing answers.
        if self.validate_duplicate_response(respondent_user, survey_id):
            raise DuplicateResponse("Respondent already submitted this survey.")

        return survey

    def _ensure_open(self, survey):
        """Raise the reason a survey takes no response today: its state or its schedule (FR-11)."""
        if survey.status == SurveyStatus.PAUSED:
            raise NotEditable("This survey is paused.")
        if survey.status == SurveyStatus.CLOSED:
            raise NotEditable("This survey has closed.")
        if not survey.can_accept_responses():
            raise NotEditable("Responses are allowed only for published surveys.")

        today = timezone.localdate()
        if survey.opens_on is not None and survey.opens_on > today:
            raise NotEditable("This survey is not open yet.")
        if survey.has_passed_closing(today):
            raise NotEditable("This survey has closed.")

    def submit_response(self, respondent_user, survey_id, answers, timings=None, device_id=None):
        """Validate and store a respondent survey submission with its answers and evidence.

        timings and device_id are optional FR-04 evidence: a malformed value is rejected, a
        missing one is not (DESIGN-INC2 2.4).
        """
        survey = self.ensure_can_answer(respondent_user, survey_id)

        questions = list(self.question_repository.find_by_survey_id(survey_id))
        question_map = {question.question_id: question for question in questions}
        answer_map = self._build_answer_map(answers)

        self._validate_required_answers(questions, answer_map)
        self._validate_all_answer_data(question_map, answer_map)
        if timings is not None:
            timings = self.quality_service.clean_timings(timings, question_map.keys())
        device_id = self.quality_service.clean_device_id(device_id)

        try:
            with transaction.atomic():
                # D-046 rule 6: the lock makes the state check and the limit count hold until
                # commit, so two parallel submits cannot both take the last place.
                survey = self.survey_repository.find_by_id_for_update(survey_id)
                if survey is None:
                    raise SurveyNotFound("Survey not found.")
                self._ensure_open(survey)
                submitted_count = None
                if survey.target_responses is not None:
                    # P-08: every submitted response counts, excluded ones too.
                    submitted_count = self.response_repository.count_submitted_for_survey(
                        survey_id
                    )
                    if submitted_count >= survey.target_responses:
                        raise NotEditable("This survey has closed.")

                # Response, answers, evidence and snapshot are stored together or not at all.
                draft = self.draft_repository.find(survey_id, respondent_user.user_id)
                response = Response(
                    survey=survey,
                    respondent=respondent_user,
                    started_at=draft.started_at if draft else None,
                )
                self._copy_profile_snapshot(response, respondent_user)
                response = self.response_repository.save(response)

                saved_answers = []
                for answer_data in answer_map.values():
                    question = question_map.get(answer_data.get("question_id"))
                    if question is None:
                        raise QuestionNotFound("Question does not belong to this survey.")

                    answer = self._build_answer(response, question, answer_data)
                    if answer is not None:
                        self.response_repository.save_answer(answer)
                        # FR-17: a multiple-answer answer's ticks are saved with it.
                        selected_options = self._selected_options(question, answer_data)
                        if selected_options:
                            self.response_repository.save_selections(answer, selected_options)
                        saved_answers.append(answer)

                # The submit's own timings win; otherwise the app's last draft save counts.
                if timings is None:
                    timings = draft.timings if draft else []
                self.quality_service.capture(
                    response,
                    questions,
                    saved_answers,
                    timings,
                    device_id,
                    draft.started_at if draft else None,
                )

                # PENDING rows commit with the answers; the analysis worker reads them later.
                self.analysis_service.queue_open_text_answers(saved_answers)
                self.draft_repository.delete(survey_id, respondent_user.user_id)

                # FR-11: the response that reaches the limit closes the survey.
                if (
                    submitted_count is not None
                    and submitted_count + 1 >= survey.target_responses
                ):
                    survey.close()
                    self.survey_repository.update(survey)
        except IntegrityError as exc:
            # A parallel submit can pass the pre-check; only this constraint means a duplicate.
            if "unique_response_per_survey_respondent" in str(exc):
                raise DuplicateResponse("Respondent already submitted this survey.") from exc
            raise

        return response

    def get_draft(self, user, survey_id):
        """Return the respondent's draft for a survey."""
        self.ensure_can_answer(user, survey_id)

        draft = self.draft_repository.find(survey_id, user.user_id)
        if draft is None:
            raise DraftNotFound("No draft for this survey.")
        return draft

    def save_draft(self, user, survey_id, answers, timings=None):
        """Replace the respondent's unsent answers; no question is required yet.

        Sent timings replace the stored ones (the app sends cumulative values); None keeps them.
        """
        survey = self.ensure_can_answer(user, survey_id)

        question_map = {
            question.question_id: question
            for question in self.question_repository.find_by_survey_id(survey_id)
        }
        answer_map = self._build_answer_map(answers)
        for answer_data in answer_map.values():
            question = question_map.get(answer_data.get("question_id"))
            if question is None:
                raise QuestionNotFound("Question does not belong to this survey.")
            self._validate_answer_data(question, answer_data, required=False)
        if timings is not None:
            timings = self.quality_service.clean_timings(timings, question_map.keys())

        stored_answers = [self._stored_draft_answer(item) for item in answer_map.values()]
        draft = self.draft_repository.find(survey_id, user.user_id)
        if draft is None:
            draft = ResponseDraft(survey=survey, respondent=user)
        draft.answers = stored_answers
        if timings is not None:
            draft.timings = timings

        try:
            with transaction.atomic():
                return self.draft_repository.save(draft)
        except IntegrityError as exc:
            # A parallel first save can pass the lookup; only this constraint means that.
            if "unique_draft_per_survey_respondent" not in str(exc):
                raise

        draft = self.draft_repository.find(survey_id, user.user_id)
        draft.answers = stored_answers
        if timings is not None:
            draft.timings = timings
        return self.draft_repository.save(draft)

    def delete_draft(self, user, survey_id):
        """Delete the respondent's draft for a survey; no error when there is none."""
        self.ensure_can_answer(user, survey_id)
        self.draft_repository.delete(survey_id, user.user_id)

    def _copy_profile_snapshot(self, response, respondent_user):
        """Copy the respondent's profile into the response as it is at submit (P-08)."""
        profile = self.profile_repository.find_by_user_id(respondent_user.user_id)
        if profile is None:
            return
        response.snap_age = profile.age
        response.snap_gender = profile.gender
        response.snap_region = profile.region
        response.snap_education = profile.education
        response.snap_occupation = profile.occupation
        response.snap_marital_status = profile.marital_status
        response.snap_interests = list(profile.interests)

    def _stored_draft_answer(self, answer_data):
        """Keep question_id and only the answer fields that have a value."""
        stored = {"question_id": answer_data["question_id"]}
        for key in ("selected_option_id", "selected_option_ids", "rating_value", "answer_value"):
            if answer_data.get(key) is not None:
                stored[key] = answer_data[key]
        return stored

    def validate_duplicate_response(self, respondent_user, survey_id):
        """Prevent a respondent from submitting more than one response to the same survey."""
        return self.response_repository.has_response_for_survey(
            survey_id,
            respondent_user.user_id,
        )

    def get_answered_surveys(self, respondent_user):
        """Return surveys already answered by the respondent without enabling resubmission."""
        self._ensure_respondent_for_answered_surveys(respondent_user)
        responses = self.response_repository.find_by_respondent_id(
            respondent_user.user_id,
        )

        return [
            {
                "survey_id": response.survey.survey_id,
                "survey_title": response.survey.title,
                "survey_description": response.survey.description,
                "submitted_at": response.submitted_at,
            }
            for response in responses
        ]

    def _ensure_respondent(self, user):
        """Ensure only respondents can submit survey responses."""
        if user.user_type != UserType.RESPONDENT:
            raise UnauthorizedAction("Only respondents can submit survey responses.")

    def _ensure_respondent_for_answered_surveys(self, user):
        """Ensure only respondents can view their answered survey history."""
        if user.user_type != UserType.RESPONDENT:
            raise UnauthorizedAction("Only respondents can view answered surveys.")

    def _build_answer_map(self, answers):
        """Index submitted answers by question and reject duplicate answer entries."""
        if not isinstance(answers, list):
            raise ValidationError("Answers must be provided as a list.")

        answer_map = {}
        for answer_data in answers:
            if not isinstance(answer_data, dict):
                raise ValidationError("Each answer must be a dictionary.")

            question_id = answer_data.get("question_id")
            if question_id is None:
                raise ValidationError("Each answer must include question_id.")

            if question_id in answer_map:
                raise ValidationError("Duplicate answers for the same question are invalid.")

            answer_map[question_id] = answer_data

        return answer_map

    def _validate_required_answers(self, questions, answer_map):
        """Ensure every required question has valid submitted data."""
        for question in questions:
            if not question.is_required:
                continue

            answer_data = answer_map.get(question.question_id)
            if answer_data is None:
                raise ValidationError("Required questions must have answers.")

            self._validate_answer_data(question, answer_data, required=True)

    def _validate_all_answer_data(self, question_map, answer_map):
        """Validate that submitted answer data matches each question type."""
        for answer_data in answer_map.values():
            question = question_map.get(answer_data.get("question_id"))
            if question is None:
                raise QuestionNotFound("Question does not belong to this survey.")

            self._validate_answer_data(question, answer_data, required=question.is_required)

    def _build_answer(self, response, question, answer_data):
        """Create the Answer object that matches the question type."""
        if not question.is_required and self._is_empty_optional_answer(question, answer_data):
            return None

        if question.question_type == QuestionType.OPEN_TEXT:
            return Answer(
                response=response,
                question=question,
                answer_value=answer_data.get("answer_value"),
            )

        if question.question_type == QuestionType.RATING_SCALE:
            return Answer(
                response=response,
                question=question,
                rating_value=answer_data.get("rating_value"),
            )

        if question.question_type == QuestionType.MULTI_SELECT:
            # The ticked options are AnswerSelection rows (_selected_options), not fields.
            return Answer(response=response, question=question)

        selected_option = self._find_question_option(
            question.question_id,
            answer_data.get("selected_option_id"),
        )
        return Answer(
            response=response,
            question=question,
            selected_option=selected_option,
        )

    def _validate_answer_data(self, question, answer_data, required):
        """Route answer validation to the correct question-type validator."""
        if question.question_type == QuestionType.OPEN_TEXT:
            self._validate_open_text_answer(answer_data, required)
        elif question.question_type == QuestionType.RATING_SCALE:
            self._validate_rating_answer(answer_data, required)
        elif question.question_type == QuestionType.MULTIPLE_CHOICE:
            self._validate_multiple_choice_answer(question, answer_data, required)
        elif question.question_type == QuestionType.MULTI_SELECT:
            self._validate_multi_select_answer(question, answer_data, required)
        else:
            raise ValidationError("Unsupported question type.")

    def _validate_open_text_answer(self, answer_data, required):
        """Validate open-text answer fields."""
        if answer_data.get("selected_option_id") is not None:
            raise ValidationError("Open-text answers must not use selected_option.")
        if answer_data.get("rating_value") is not None:
            raise ValidationError("Open-text answers must not use rating_value.")
        if answer_data.get("selected_option_ids") is not None:
            raise ValidationError("Open-text answers must not use selected_option_ids.")

        answer_value = answer_data.get("answer_value")
        if answer_value is not None:
            if not isinstance(answer_value, str):
                raise ValidationError("Open-text answers must use text answer_value.")
            if len(answer_value) > self.MAX_OPEN_TEXT_LENGTH:
                raise ValidationError(
                    f"Open-text answers must not exceed {self.MAX_OPEN_TEXT_LENGTH} characters."
                )

        if required and (not isinstance(answer_value, str) or not answer_value.strip()):
            raise ValidationError("Required open-text answers must not be blank.")

    def _validate_rating_answer(self, answer_data, required):
        """Validate rating-scale answer fields."""
        if answer_data.get("selected_option_id") is not None:
            raise ValidationError("Rating-scale answers must not use selected_option.")
        if answer_data.get("answer_value") is not None:
            raise ValidationError("Rating-scale answers must not use answer_value.")
        if answer_data.get("selected_option_ids") is not None:
            raise ValidationError("Rating-scale answers must not use selected_option_ids.")

        rating_value = answer_data.get("rating_value")
        if required or rating_value is not None:
            if (
                type(rating_value) is not int
                or rating_value < self.MIN_RATING
                or rating_value > self.MAX_RATING
            ):
                raise ValidationError("Rating value must be an integer from 1 to 5.")

    def _validate_multiple_choice_answer(self, question, answer_data, required):
        """Validate multiple-choice answer fields and selected option ownership."""
        if answer_data.get("answer_value") is not None:
            raise ValidationError("Multiple-choice answers must not use answer_value.")
        if answer_data.get("rating_value") is not None:
            raise ValidationError("Multiple-choice answers must not use rating_value.")
        if answer_data.get("selected_option_ids") is not None:
            raise ValidationError("Multiple-choice answers must not use selected_option_ids.")

        selected_option_id = answer_data.get("selected_option_id")
        if required and selected_option_id is None:
            raise ValidationError("Multiple-choice answers must include selected_option.")

        if selected_option_id is not None:
            self._find_question_option(question.question_id, selected_option_id)

    def _validate_multi_select_answer(self, question, answer_data, required):
        """Validate multiple-answer fields: a list of distinct option ids of the question."""
        if answer_data.get("answer_value") is not None:
            raise ValidationError("Multiple-answer questions must not use answer_value.")
        if answer_data.get("rating_value") is not None:
            raise ValidationError("Multiple-answer questions must not use rating_value.")
        if answer_data.get("selected_option_id") is not None:
            raise ValidationError("Multiple-answer questions must not use selected_option_id.")

        selected_option_ids = answer_data.get("selected_option_ids")
        if selected_option_ids is not None:
            if not isinstance(selected_option_ids, list) or any(
                type(option_id) is not int for option_id in selected_option_ids
            ):
                raise ValidationError("selected_option_ids must be a list of option ids.")
            option_ids = {
                option.option_id
                for option in self.question_repository.find_options_by_question_id(
                    question.question_id
                )
            }
            if any(option_id not in option_ids for option_id in selected_option_ids):
                raise ValidationError("Each selected option must belong to this question.")
            if len(set(selected_option_ids)) != len(selected_option_ids):
                raise ValidationError("Select each option only once.")

        if required and not selected_option_ids:
            raise ValidationError("Multiple-answer questions need at least one selected option.")

    def _selected_options(self, question, answer_data):
        """Return the validated ticked options of a multiple-answer answer, in the sent order."""
        if question.question_type != QuestionType.MULTI_SELECT:
            return []
        options = {
            option.option_id: option
            for option in self.question_repository.find_options_by_question_id(
                question.question_id
            )
        }
        return [options[option_id] for option_id in answer_data.get("selected_option_ids") or []]

    def _find_question_option(self, question_id, selected_option_id):
        """Return the selected option only if it belongs to the question."""
        for option in self.question_repository.find_options_by_question_id(question_id):
            if option.option_id == selected_option_id:
                return option

        raise ValidationError("Selected option must belong to the answered question.")

    def _is_empty_optional_answer(self, question, answer_data):
        """Return whether an optional answer has no meaningful submitted value."""
        if question.question_type == QuestionType.OPEN_TEXT:
            answer_value = answer_data.get("answer_value")
            return answer_value is None or not answer_value.strip()
        if question.question_type == QuestionType.RATING_SCALE:
            return answer_data.get("rating_value") is None
        if question.question_type == QuestionType.MULTI_SELECT:
            return not answer_data.get("selected_option_ids")
        return answer_data.get("selected_option_id") is None
