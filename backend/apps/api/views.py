from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from services.account_email_service import AccountEmailService
from services.authentication_service import AuthenticationService
from services.profile_service import ProfileService
from services.question_service import QuestionService
from services.response_service import ResponseService
from services.survey_service import SurveyService

from .serializers import (
    AnsweredSurveySerializer,
    DraftSerializer,
    EligibleSurveySerializer,
    ErrorSerializer,
    InvitationSerializer,
    LogoutSerializer,
    ProfileOptionsSerializer,
    ProfileSerializer,
    RegisterSerializer,
    ResponseCreatedSerializer,
    SaveDraftSerializer,
    SubmitResponseSerializer,
    SurveyDetailSerializer,
    TokenPairSerializer,
    LoginSerializer,
    UserSerializer,
)

AUTH_TAG = ["auth"]
ME_TAG = ["me"]
PROFILE_TAG = ["profile"]
SURVEY_TAG = ["surveys"]


class PublicAPIView(APIView):
    """Base for endpoints that need no token (register, token)."""

    authentication_classes = []
    permission_classes = [AllowAny]


class RegisterView(PublicAPIView):
    throttle_scope = "auth_register"

    @extend_schema(
        tags=AUTH_TAG,
        request=RegisterSerializer,
        responses={201: UserSerializer},
        summary="Register a respondent account",
    )
    def post(self, request):
        """Create a respondent and profile through AuthenticationService."""
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = AuthenticationService().register_respondent(
            data["name"],
            data["email"],
            data["password"],
            data["age"],
            data["gender"],
            data["region"],
            data["interests"],
        )
        AccountEmailService().send_confirmation(user, request.build_absolute_uri("/"))
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class TokenView(PublicAPIView):
    throttle_scope = "auth_token"

    @extend_schema(
        tags=AUTH_TAG,
        request=LoginSerializer,
        responses={200: TokenPairSerializer, 403: ErrorSerializer},
        summary="Exchange email and password for access and refresh tokens",
    )
    def post(self, request):
        """Authenticate through AuthenticationService, then issue a JWT pair."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = AuthenticationService().authenticate_user(
            serializer.validated_data["email"],
            serializer.validated_data["password"],
        )
        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


class LogoutView(PublicAPIView):
    throttle_scope = "auth_logout"

    @extend_schema(
        tags=AUTH_TAG,
        request=LogoutSerializer,
        responses={
            204: None,
            400: ErrorSerializer,
        },
        summary="Revoke and blacklist a refresh token on logout",
    )
    def post(self, request):
        """Blacklist the provided refresh token."""
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return Response(
                {"error": {"code": "invalid_token", "message": "Invalid or expired token."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TokenRefresh(TokenRefreshView):
    throttle_scope = "auth_refresh"

    @extend_schema(tags=AUTH_TAG, summary="Exchange a refresh token for a new access token")
    def post(self, request, *args, **kwargs):
        """Return a new access token for a valid refresh token."""
        return super().post(request, *args, **kwargs)


class MeView(APIView):
    @extend_schema(
        tags=ME_TAG,
        responses={200: UserSerializer},
        summary="Signed-in respondent account data",
    )
    def get(self, request):
        """Return the account data of the authenticated respondent."""
        return Response(UserSerializer(request.user).data)


class ProfileView(APIView):
    @extend_schema(
        tags=ME_TAG,
        responses={200: ProfileSerializer},
        summary="Read the demographic profile",
    )
    def get(self, request):
        """Return the demographic profile through ProfileService."""
        profile = ProfileService().get_profile(request.user)
        if profile is None:
            raise NotFound("Demographic profile not found.")
        return Response(ProfileSerializer(profile).data)

    @extend_schema(
        tags=ME_TAG,
        request=ProfileSerializer,
        responses={200: ProfileSerializer},
        summary="Replace the demographic profile",
    )
    def put(self, request):
        """Create or update the demographic profile through ProfileService."""
        serializer = ProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Full replace: an omitted optional field arrives as "" and clears the stored value.
        profile = ProfileService().update_profile(
            request.user,
            data["age"],
            data["gender"],
            data["region"],
            data["interests"],
            data["education"],
            data["occupation"],
            data["marital_status"],
        )
        return Response(ProfileSerializer(profile).data)


class ProfileOptionsView(PublicAPIView):
    # No throttle_scope: ScopedRateThrottle does not limit this public read.

    @extend_schema(
        tags=PROFILE_TAG,
        responses={200: ProfileOptionsSerializer},
        summary="Fixed lists for the profile fields (public)",
    )
    def get(self, request):
        """Return the profile lists through ProfileService."""
        return Response(ProfileOptionsSerializer(ProfileService().options()).data)


class EligibleSurveysView(APIView):
    @extend_schema(
        tags=SURVEY_TAG,
        responses={200: EligibleSurveySerializer(many=True)},
        summary="Surveys matching the respondent profile that are not answered yet",
    )
    def get(self, request):
        """List eligible surveys through SurveyService."""
        items = SurveyService().get_eligible_survey_items(request.user)
        return Response(EligibleSurveySerializer(items, many=True).data)


class SurveyDetailView(APIView):
    @extend_schema(
        tags=SURVEY_TAG,
        responses={
            200: SurveyDetailSerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
        summary="Survey with its questions and options",
    )
    def get(self, request, survey_id):
        """Return the response form through QuestionService."""
        form = QuestionService().get_response_form(request.user, survey_id)
        return Response(SurveyDetailSerializer(form).data)


class InvitationView(APIView):
    # No throttle_scope: the token is 128 random bits.

    @extend_schema(
        tags=SURVEY_TAG,
        responses={
            200: InvitationSerializer,
            401: ErrorSerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
        },
        summary="Turn an invitation token into a survey id",
    )
    def get(self, request, token):
        """Resolve the invitation token through SurveyService (FR-10)."""
        invitation = SurveyService().resolve_invitation(request.user, token)
        return Response(InvitationSerializer(invitation).data)


SUBMIT_REQUEST_EXAMPLE = OpenApiExample(
    "Answer a choice, a rating, an open-text and a multiple-answer question",
    value={
        "answers": [
            {"question_id": 1, "selected_option_id": 2},
            {"question_id": 2, "rating_value": 4},
            {"question_id": 3, "answer_value": "Clear and quick."},
            {"question_id": 4, "selected_option_ids": [7, 9]},
        ],
        "timings": [
            {"question_id": 1, "active_ms": 4200},
            {"question_id": 2, "active_ms": 3100},
            {"question_id": 3, "active_ms": 15800},
        ],
        "device_id": "3f9c2a7e-51b4-4d0e-9a3c-7b1d2e8f6a40",
    },
    request_only=True,
)
SUBMIT_RESPONSE_EXAMPLE = OpenApiExample(
    "Stored response",
    value={"id": 17, "survey_id": 5, "submitted_at": "2026-10-23T09:30:00Z"},
    response_only=True,
    status_codes=["201"],
)
SUBMIT_ERROR_EXAMPLE = OpenApiExample(
    "Missing required answer",
    value={
        "error": {
            "code": "validation_error",
            "message": "Required questions must have answers.",
        }
    },
    response_only=True,
    status_codes=["400"],
)


class SubmitResponseView(APIView):
    # ScopedRateThrottle keys a signed-in request by user id: the limit is per respondent.
    throttle_scope = "survey_submit"

    @extend_schema(
        tags=SURVEY_TAG,
        request=SubmitResponseSerializer,
        responses={
            201: ResponseCreatedSerializer,
            400: ErrorSerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
            429: ErrorSerializer,
        },
        examples=[SUBMIT_REQUEST_EXAMPLE, SUBMIT_RESPONSE_EXAMPLE, SUBMIT_ERROR_EXAMPLE],
        summary="Submit answers to a survey",
    )
    def post(self, request, survey_id):
        """Validate and store the submission through ResponseService."""
        serializer = SubmitResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        answers = [dict(answer) for answer in data["answers"]]
        timings = [dict(entry) for entry in data["timings"]] if "timings" in data else None

        response = ResponseService().submit_response(
            request.user,
            survey_id,
            answers,
            timings=timings,
            device_id=data.get("device_id"),
        )
        return Response(
            ResponseCreatedSerializer(response).data,
            status=status.HTTP_201_CREATED,
        )


DRAFT_REQUEST_EXAMPLE = OpenApiExample(
    "Save the answers given so far",
    value={
        "answers": [
            {"question_id": 1, "selected_option_id": 2},
            {"question_id": 3, "answer_value": "Clear so far."},
            {"question_id": 4, "selected_option_ids": [7, 9]},
        ],
        "timings": [
            {"question_id": 1, "active_ms": 4200},
            {"question_id": 3, "active_ms": 9600},
        ],
    },
    request_only=True,
)
DRAFT_RESPONSE_EXAMPLE = OpenApiExample(
    "Stored draft",
    value={
        "survey_id": 5,
        "answers": [
            {"question_id": 1, "selected_option_id": 2},
            {"question_id": 3, "answer_value": "Clear so far."},
            {"question_id": 4, "selected_option_ids": [7, 9]},
        ],
        "timings": [
            {"question_id": 1, "active_ms": 4200},
            {"question_id": 3, "active_ms": 9600},
        ],
        "started_at": "2026-11-08T09:30:00Z",
        "updated_at": "2026-11-08T09:34:00Z",
    },
    response_only=True,
    status_codes=["200"],
)


class DraftView(APIView):
    @extend_schema(
        tags=SURVEY_TAG,
        responses={
            200: DraftSerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
        summary="Load the respondent's draft for a survey",
    )
    def get(self, request, survey_id):
        """Return the stored draft through ResponseService."""
        draft = ResponseService().get_draft(request.user, survey_id)
        return Response(DraftSerializer(draft).data)

    @extend_schema(
        tags=SURVEY_TAG,
        request=SaveDraftSerializer,
        responses={
            200: DraftSerializer,
            400: ErrorSerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
        examples=[DRAFT_REQUEST_EXAMPLE, DRAFT_RESPONSE_EXAMPLE],
        summary="Save the respondent's draft for a survey (full replace)",
    )
    def put(self, request, survey_id):
        """Validate and store the draft through ResponseService."""
        serializer = SaveDraftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        answers = [dict(answer) for answer in data["answers"]]
        timings = [dict(entry) for entry in data["timings"]] if "timings" in data else None

        draft = ResponseService().save_draft(request.user, survey_id, answers, timings=timings)
        return Response(DraftSerializer(draft).data)

    @extend_schema(
        tags=SURVEY_TAG,
        responses={
            204: None,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
        summary="Delete the respondent's draft for a survey",
    )
    def delete(self, request, survey_id):
        """Delete the draft through ResponseService."""
        ResponseService().delete_draft(request.user, survey_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AnsweredSurveysView(APIView):
    @extend_schema(
        tags=ME_TAG,
        responses={200: AnsweredSurveySerializer(many=True)},
        summary="Surveys the respondent already answered",
    )
    def get(self, request):
        """List answered survey history through ResponseService."""
        rows = ResponseService().get_answered_surveys(request.user)
        return Response(AnsweredSurveySerializer(rows, many=True).data)
