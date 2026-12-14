"""TASK-76: the admin overview figures come from AdminService, for admins only."""

import pytest

from apps.core.models import User
from core.enums import AccountStatus, UserType
from core.exceptions import UnauthorizedAction
from services.admin_service import AdminService
from tests.review_helpers import create_admin

pytestmark = pytest.mark.django_db


def make_user(email, user_type, status=AccountStatus.ACTIVE):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="User",
        user_type=user_type,
        account_status=status,
    )


def test_get_overview_counts_for_an_admin():
    make_user("p1@example.com", UserType.SERVICE_PROVIDER)
    make_user("p2@example.com", UserType.SERVICE_PROVIDER, AccountStatus.SUSPENDED)
    make_user("r1@example.com", UserType.RESPONDENT)
    make_user("r2@example.com", UserType.RESPONDENT)
    make_user("r3@example.com", UserType.RESPONDENT, AccountStatus.SUSPENDED)

    counts = AdminService().get_overview_counts(create_admin())

    assert counts == {"providers": 2, "respondents": 3, "suspended": 2}


def test_get_overview_counts_with_no_accounts_is_zero():
    counts = AdminService().get_overview_counts(create_admin())

    assert counts == {"providers": 0, "respondents": 0, "suspended": 0}


def test_get_overview_counts_is_refused_for_a_provider():
    provider = make_user("p@example.com", UserType.SERVICE_PROVIDER)

    with pytest.raises(UnauthorizedAction):
        AdminService().get_overview_counts(provider)
