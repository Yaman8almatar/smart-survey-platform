"""TASK-75 (FR-15, UC-15): the admin finds accounts by name or email, role and status."""

import datetime

import pytest
from django.utils import timezone

from apps.core.models import User
from core.enums import AccountStatus, UserType
from repositories.user_repository import UserRepository
from services.admin_service import AdminService

pytestmark = pytest.mark.django_db


def make_user(email, name, user_type=UserType.RESPONDENT, status=AccountStatus.ACTIVE):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name=name,
        user_type=user_type,
        account_status=status,
    )


@pytest.fixture
def accounts():
    return {
        "lina": make_user("lina.haddad@example.com", "Lina Haddad"),
        "omar": make_user(
            "omar@provider.org", "Omar Saleh", UserType.SERVICE_PROVIDER, AccountStatus.SUSPENDED
        ),
        "sara": make_user("sara@example.com", "Sara Haddad", UserType.SERVICE_PROVIDER),
        "admin": make_user("root@example.com", "Root", UserType.ADMIN),
    }


def emails(users):
    return [user.email for user in users]


def test_a_part_of_a_name_matches_in_any_case(accounts):
    found = UserRepository().search_accounts("hADDAD", None, None)

    assert sorted(emails(found)) == ["lina.haddad@example.com", "sara@example.com"]


def test_a_part_of_an_email_matches_in_another_letter_case(accounts):
    found = UserRepository().search_accounts("PROVIDER.ORG", None, None)

    assert emails(found) == ["omar@provider.org"]


def test_the_role_filters(accounts):
    found = UserRepository().search_accounts("", UserType.SERVICE_PROVIDER, None)

    assert sorted(emails(found)) == ["omar@provider.org", "sara@example.com"]


def test_the_status_filters(accounts):
    found = UserRepository().search_accounts("", None, AccountStatus.SUSPENDED)

    assert emails(found) == ["omar@provider.org"]


def test_the_three_filters_together(accounts):
    found = UserRepository().search_accounts(
        "haddad", UserType.SERVICE_PROVIDER, AccountStatus.ACTIVE
    )

    assert emails(found) == ["sara@example.com"]


def test_an_empty_query_matches_everyone_newest_first(accounts):
    now = timezone.now()
    for minutes, key in enumerate(["sara", "admin", "lina", "omar"]):
        User.objects.filter(pk=accounts[key].pk).update(
            created_at=now - datetime.timedelta(minutes=minutes)
        )

    found = UserRepository().search_accounts("", None, None)

    assert emails(found) == [
        "sara@example.com",
        "root@example.com",
        "lina.haddad@example.com",
        "omar@provider.org",
    ]


def test_the_same_creation_time_falls_back_to_the_newest_id(accounts):
    same = timezone.now()
    User.objects.update(created_at=same)

    found = list(UserRepository().search_accounts("", None, None))

    assert [user.user_id for user in found] == sorted(
        (user.user_id for user in found), reverse=True
    )


def test_the_service_keeps_the_action_flags_over_the_search(accounts):
    items = AdminService().list_user_management_items(accounts["admin"], query="omar")

    assert len(items) == 1
    assert items[0]["user"].email == "omar@provider.org"
    assert items[0]["can_activate"] is True
    assert items[0]["can_suspend"] is False


def test_the_service_with_only_the_admin_lists_every_account(accounts):
    items = AdminService().list_user_management_items(accounts["admin"])

    assert len(items) == 4
