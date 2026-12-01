"""TASK-75 (FR-15, UC-15): search, filters and pages on the admin user management page."""

import datetime
from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.models import User
from core.enums import AccountStatus, UserType
from tests.review_helpers import create_admin

pytestmark = pytest.mark.django_db

URL = reverse("admin_panel:user_management")


def make_user(email, name, user_type=UserType.RESPONDENT, status=AccountStatus.ACTIVE):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name=name,
        user_type=user_type,
        account_status=status,
    )


@pytest.fixture
def admin():
    return create_admin("search-admin@example.com")


@pytest.fixture
def admin_client(client, admin):
    client.force_login(admin)
    return client


def page(admin_client, **params):
    return admin_client.get(URL, params).content.decode()


def test_the_form_shows_and_keeps_the_values_sent(admin_client):
    html = page(admin_client, q="lina", type="RESPONDENT", status="SUSPENDED")

    assert 'placeholder="Search by name or email"' in html
    assert 'type="search"' in html
    assert 'value="lina"' in html
    assert '<option value="RESPONDENT" selected>' in html
    assert '<option value="SUSPENDED" selected>' in html
    assert "All roles" in html
    assert "All statuses" in html
    assert ">Clear<" in html or "Clear\n" in html


def test_search_by_name_shows_one_account(admin_client):
    make_user("lina@example.com", "Lina Haddad")
    make_user("omar@example.com", "Omar Saleh")

    html = page(admin_client, q="LINA")

    assert "lina@example.com" in html
    assert "omar@example.com" not in html
    assert "1 account" in html
    assert "1 accounts" not in html


def test_role_and_status_filter_the_rows(admin_client):
    make_user("provider@example.com", "Prov", UserType.SERVICE_PROVIDER, AccountStatus.SUSPENDED)
    make_user("respondent@example.com", "Resp", UserType.RESPONDENT, AccountStatus.SUSPENDED)

    html = page(admin_client, type="SERVICE_PROVIDER", status="SUSPENDED")

    assert "provider@example.com" in html
    assert "respondent@example.com" not in html


def test_an_unknown_type_or_status_is_ignored(admin_client):
    make_user("lina@example.com", "Lina")

    html = page(admin_client, type="WIZARD", status="ASLEEP")

    assert "lina@example.com" in html
    assert "search-admin@example.com" in html
    assert "2 accounts" in html


def test_no_match_shows_the_sentence_in_place_of_the_table(admin_client):
    html = page(admin_client, q="nobody-like-this")

    assert "No account matches your search." in html
    assert "<table" not in html


def test_thirty_accounts_give_twenty_five_then_five(admin_client):
    now = timezone.now()
    for number in range(30):
        user = make_user(f"bulk{number:02d}@example.com", f"Bulk {number:02d}")
        User.objects.filter(pk=user.pk).update(created_at=now - datetime.timedelta(minutes=number))

    first = page(admin_client, q="bulk")
    second = page(admin_client, q="bulk", page="2")

    assert "30 accounts" in first
    assert first.count("@example.com</td>") == 25
    assert "bulk00@example.com" in first
    assert "Page 1 of 2" in first
    assert "Next" in first
    assert second.count("@example.com</td>") == 5
    assert "bulk29@example.com" in second
    assert "Page 2 of 2" in second
    assert "Previous" in second
    assert "q=bulk" in second


def test_a_bad_page_number_shows_the_nearest_page(admin_client):
    html = page(admin_client, page="99")

    assert "search-admin@example.com" in html


def test_a_non_admin_is_still_sent_away(client):
    respondent = make_user("resp@example.com", "Resp")
    client.force_login(respondent)

    response = client.get(URL)

    assert response.status_code == 302
    assert response["Location"] == reverse("users:login")


def test_after_a_suspend_the_redirect_keeps_q_and_page_and_nothing_else(admin_client):
    target = make_user("target@example.com", "Target")

    response = admin_client.post(
        URL,
        {
            "user_id": target.user_id,
            "action": "suspend",
            "q": "tar get",
            "page": "2",
            "next": "https://evil.example.com/",
        },
    )

    assert response.status_code == 302
    location = urlsplit(response["Location"])
    assert location.scheme == "" and location.netloc == ""
    assert location.path == URL
    assert parse_qs(location.query) == {"q": ["tar get"], "page": ["2"]}
    target.refresh_from_db()
    assert target.account_status == AccountStatus.SUSPENDED


def test_an_action_without_filters_returns_to_the_plain_page(admin_client):
    target = make_user("target@example.com", "Target")

    response = admin_client.post(URL, {"user_id": target.user_id, "action": "suspend"})

    assert response["Location"] == URL
