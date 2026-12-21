"""TASK-89: the website log-in page has the API's attempt limit and keeps spaces in passwords."""

import pytest
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.core.models import User
from core.enums import UserType
from services.account_email_service import email_confirmation_token

LIMIT = 10
PASSWORD = "strong-password"
TOKEN_URL = "/api/v1/auth/token/"
WRONG_PASSWORD = "Invalid email or password."
TOO_MANY = "Too many log-in attempts. Wait a minute and try again."

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    """Start every test with no log-in attempts counted."""
    cache.clear()


@pytest.fixture
def provider():
    return make_provider(PASSWORD)


def make_provider(password):
    return User.objects.create_user(
        email="omar@example.com",
        password=password,
        name="Omar",
        user_type=UserType.SERVICE_PROVIDER,
    )


def log_in(client, password="wrong-password", **extra):
    return client.post(
        reverse("users:login"), {"email": "omar@example.com", "password": password}, **extra
    )


def use_up_the_limit(client, **extra):
    return [log_in(client, **extra) for _ in range(LIMIT)]


def messages_of(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


def confirm_email(client, email):
    """Open the emailed confirmation link of a new account."""
    user = User.objects.get(email=email)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_confirmation_token.make_token(user)
    client.get(reverse("users:confirm_email", args=[uid, token]))


# Attempt limit


def test_ten_wrong_passwords_get_the_normal_answer(client, provider):
    responses = use_up_the_limit(client)

    assert [r.status_code for r in responses] == [200] * LIMIT
    assert [messages_of(r) for r in responses] == [[WRONG_PASSWORD]] * LIMIT


def test_the_eleventh_attempt_is_refused_with_the_message(client, provider):
    use_up_the_limit(client)

    response = log_in(client)

    assert response.status_code == 429
    assert messages_of(response) == [TOO_MANY]
    assert TOO_MANY in response.content.decode()


def test_a_correct_password_over_the_limit_is_refused(client, provider):
    use_up_the_limit(client)

    response = log_in(client, PASSWORD)

    assert response.status_code == 429
    assert "_auth_user_id" not in client.session


def test_opening_the_page_is_never_refused(client, provider):
    use_up_the_limit(client)
    log_in(client)

    responses = [client.get(reverse("users:login")) for _ in range(LIMIT + 1)]

    assert [r.status_code for r in responses] == [200] * (LIMIT + 1)


def test_opening_the_page_is_not_counted(client, provider):
    for _ in range(LIMIT + 1):
        client.get(reverse("users:login"))

    assert log_in(client, PASSWORD).status_code == 302


def test_another_address_has_its_own_count(client, provider):
    use_up_the_limit(client, REMOTE_ADDR="192.0.2.1")

    first = log_in(client, REMOTE_ADDR="192.0.2.1")
    other = log_in(client, REMOTE_ADDR="192.0.2.2")

    assert first.status_code == 429
    assert other.status_code == 200


def test_changing_x_forwarded_for_does_not_reset_the_limit(client, provider):
    statuses = [
        log_in(client, HTTP_X_FORWARDED_FOR=f"10.0.0.{n}").status_code for n in range(LIMIT + 1)
    ]

    assert statuses == [200] * LIMIT + [429]


# Spaces in passwords


def test_a_password_that_ends_with_a_space_logs_in(client):
    make_provider(PASSWORD + " ")

    response = log_in(client, PASSWORD + " ")

    assert response.status_code == 302
    assert "_auth_user_id" in client.session


def test_a_respondent_registered_with_a_leading_space_can_use_the_app(client):
    password = " " + PASSWORD
    client.post(
        reverse("users:register_respondent"),
        {
            "name": "Sara",
            "email": "sara@example.com",
            "password": password,
            "confirm_password": password,
            "age": 28,
            "gender": "FEMALE",
            "region": "ALEPPO",
            "interests": ["EDUCATION"],
        },
    )
    confirm_email(client, "sara@example.com")

    response = client.post(
        TOKEN_URL,
        {"email": "sara@example.com", "password": password},
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.json()["access"]


def test_a_provider_registered_with_a_leading_space_keeps_it(client):
    password = " " + PASSWORD
    client.post(
        reverse("users:register_service_provider"),
        {
            "name": "Omar",
            "email": "omar@example.com",
            "password": password,
            "confirm_password": password,
        },
    )

    assert User.objects.get(email="omar@example.com").check_password(password)
