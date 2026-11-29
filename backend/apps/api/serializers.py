from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from core.enums import Education, Gender, Governorate, Interest, MaritalStatus, Occupation

REGISTRATION_GENDERS = [Gender.MALE, Gender.FEMALE]


class UserSerializer(serializers.Serializer):
    """Public account data of the signed-in user."""

    id = serializers.IntegerField(source="user_id", read_only=True)
    email = serializers.EmailField(read_only=True)
    name = serializers.CharField(read_only=True)
    role = serializers.CharField(source="user_type", read_only=True)


def _optional_choice(choices, message):
    """Optional list field: an omitted value becomes "" (not answered)."""
    return serializers.ChoiceField(
        choices=choices,
        required=False,
        allow_blank=True,
        default="",
        error_messages={"invalid_choice": message},
    )


class ProfileFieldsSerializer(serializers.Serializer):
    """The four required profile details shared by registration and the profile."""

    age = serializers.IntegerField(min_value=1, max_value=120)
    gender = serializers.ChoiceField(choices=REGISTRATION_GENDERS)
    region = serializers.ChoiceField(
        choices=Governorate.choices,
        error_messages={"invalid_choice": "Choose a governorate from the list."},
    )
    interests = serializers.ListField(
        child=serializers.ChoiceField(
            choices=Interest.choices,
            error_messages={"invalid_choice": "Choose interests from the list."},
        ),
        allow_empty=False,
        error_messages={"empty": "Choose at least one interest."},
    )

    def validate_interests(self, value):
        """Reject a repeated interest code."""
        if len(set(value)) != len(value):
            raise serializers.ValidationError("Choose each interest only once.")
        return value


class ProfileSerializer(ProfileFieldsSerializer):
    """Demographic profile used for survey targeting; PUT replaces every field."""

    education = _optional_choice(
        Education.choices, "Choose an education level from the list."
    )
    occupation = _optional_choice(Occupation.choices, "Choose an occupation from the list.")
    marital_status = _optional_choice(
        MaritalStatus.choices, "Choose a marital status from the list."
    )
    completion_percent = serializers.IntegerField(read_only=True)


class ChoiceOptionSerializer(serializers.Serializer):
    """One entry of a fixed profile list."""

    code = serializers.CharField()
    label = serializers.CharField()


class ProfileOptionsSerializer(serializers.Serializer):
    """The fixed profile lists, each in display order."""

    governorates = ChoiceOptionSerializer(many=True)
    education = ChoiceOptionSerializer(many=True)
    occupation = ChoiceOptionSerializer(many=True)
    marital_status = ChoiceOptionSerializer(many=True)
    interests = ChoiceOptionSerializer(many=True)


class RegisterSerializer(ProfileFieldsSerializer):
    """Respondent registration input; business rules stay in AuthenticationService."""

    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_password(self, value):
        """Validate password complexity against Django password validators."""
        try:
            validate_password(value)
        except DjangoValidationError as err:
            raise serializers.ValidationError(err.messages)
        return value


class LoginSerializer(serializers.Serializer):
    """Email and password login input."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class TokenPairSerializer(serializers.Serializer):
    """Access and refresh JWT pair."""

    access = serializers.CharField()
    refresh = serializers.CharField()


class EligibleSurveySerializer(serializers.Serializer):
    """One eligible survey row with its question count, expected minutes and publish date."""

    id = serializers.IntegerField(source="survey.survey_id")
    title = serializers.CharField(source="survey.title")
    description = serializers.CharField(source="survey.description")
    question_count = serializers.IntegerField()
    expected_minutes = serializers.IntegerField()
    published_on = serializers.DateField(allow_null=True)
    closes_on = serializers.DateField(allow_null=True)


class OptionSerializer(serializers.Serializer):
    """One answer choice of a multiple-choice question."""

    id = serializers.IntegerField(source="option_id")
    text = serializers.CharField(source="option_text")


class QuestionSerializer(serializers.Serializer):
    """One question of the response form."""

    id = serializers.IntegerField(source="question_id")
    text = serializers.CharField(source="question_text")
    type = serializers.CharField(source="question_type")
    is_required = serializers.BooleanField()
    order_index = serializers.IntegerField()
    options = OptionSerializer(many=True)
    rating_values = serializers.SerializerMethodField()

    @extend_schema_field(serializers.ListField(child=serializers.IntegerField()))
    def get_rating_values(self, question):
        """Offer rating values only for rating-scale questions."""
        return question["rating_values"] if question["is_rating_scale"] else []


class SurveyDetailSerializer(serializers.Serializer):
    """Survey header with its ordered response-form questions."""

    id = serializers.IntegerField(source="survey.survey_id")
    title = serializers.CharField(source="survey.title")
    description = serializers.CharField(source="survey.description")
    questions = QuestionSerializer(many=True)


class InvitationSerializer(serializers.Serializer):
    """The survey an invitation token names (FR-10); the app opens it next."""

    survey_id = serializers.IntegerField()
    profile_complete = serializers.BooleanField()


class AnswerSerializer(serializers.Serializer):
    """One submitted answer; type rules per question are checked by ResponseService."""

    question_id = serializers.IntegerField()
    answer_value = serializers.CharField(
        max_length=2000,
        required=False,
        allow_null=True,
        allow_blank=True,
        trim_whitespace=False,
    )
    rating_value = serializers.IntegerField(required=False, allow_null=True)
    selected_option_id = serializers.IntegerField(required=False, allow_null=True)
    # FR-17: the ticked options of a multiple-answer question.
    selected_option_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_null=True,
        allow_empty=True,
    )


class LogoutSerializer(serializers.Serializer):
    """Refresh token payload for blacklisting on logout."""

    refresh = serializers.CharField()


class TimingSerializer(serializers.Serializer):
    """Cumulative active time on one question (FR-04); QualityService checks the rest."""

    question_id = serializers.IntegerField()
    active_ms = serializers.IntegerField(min_value=0, max_value=3_600_000)


class SubmitResponseSerializer(serializers.Serializer):
    """Body of a survey submission; timings and device_id are optional evidence (FR-04)."""

    answers = AnswerSerializer(many=True)
    timings = TimingSerializer(many=True, required=False)
    device_id = serializers.RegexField(r"^[A-Za-z0-9_-]{16,64}$", required=False)


class SaveDraftSerializer(serializers.Serializer):
    """Body of a draft save; the sent answers replace the stored ones, and so do timings."""

    answers = AnswerSerializer(many=True)
    timings = TimingSerializer(many=True, required=False)


class DraftSerializer(serializers.Serializer):
    """A stored draft; answers hold only the keys that have a value."""

    survey_id = serializers.IntegerField()
    answers = serializers.ListField(child=serializers.DictField())
    timings = TimingSerializer(many=True)
    started_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class ResponseCreatedSerializer(serializers.Serializer):
    """Receipt of a stored response."""

    id = serializers.IntegerField(source="response_id")
    survey_id = serializers.IntegerField()
    submitted_at = serializers.DateTimeField()


class AnsweredSurveySerializer(serializers.Serializer):
    """One row of the answered survey history."""

    survey_id = serializers.IntegerField()
    title = serializers.CharField(source="survey_title")
    description = serializers.CharField(source="survey_description")
    submitted_at = serializers.DateTimeField()


class ErrorBodySerializer(serializers.Serializer):
    """Error details shared by every endpoint."""

    code = serializers.CharField()
    message = serializers.CharField()
    fields = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField()),
        required=False,
    )


class ErrorSerializer(serializers.Serializer):
    """Error envelope returned for every failed request."""

    error = ErrorBodySerializer()
