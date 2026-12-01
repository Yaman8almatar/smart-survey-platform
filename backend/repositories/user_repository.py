from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from apps.core.models import User
from repositories.date_ranges import aware_day_range


class UserRepository:
    """Provides database access for user accounts and account report metrics."""

    def find_by_id(self, user_id):
        """Return a user account by its primary key."""
        return User.objects.filter(user_id=user_id).first()

    def find_by_email(self, email):
        """Return a user account by email address (case-insensitive)."""
        if not email:
            return None
        return User.objects.filter(email__iexact=email.strip()).first()

    def email_exists(self, email):
        """Return whether an email is already registered (case-insensitive)."""
        if not email:
            return False
        return User.objects.filter(email__iexact=email.strip()).exists()

    def save(self, user):
        """Persist a user account."""
        user.save()
        return user

    def delete(self, user):
        """Delete a user account record."""
        user.delete()

    def update(self, user):
        """Persist changes to a user account."""
        user.save()
        return user

    def blacklist_refresh_tokens(self, user):
        """Blacklist every outstanding refresh token of the user (ends its app sessions)."""
        BlacklistedToken.objects.bulk_create(
            [BlacklistedToken(token=token) for token in OutstandingToken.objects.filter(user=user)],
            ignore_conflicts=True,
        )

    def list_all(self):
        """Return all user accounts for admin review."""
        return User.objects.all()

    def search_accounts(self, query, user_type, account_status):
        """Return accounts whose name or email contains the query, newest first (FR-15)."""
        accounts = User.objects.all()
        query = (query or "").strip()
        if query:
            accounts = accounts.filter(Q(name__icontains=query) | Q(email__icontains=query))
        if user_type:
            accounts = accounts.filter(user_type=user_type)
        if account_status:
            accounts = accounts.filter(account_status=account_status)
        return accounts.order_by("-created_at", "-user_id")

    def count_by_user_type(self):
        """Return user counts grouped by platform role."""
        return (
            User.objects.values("user_type")
            .annotate(count=Count("user_id"))
            .order_by("user_type")
        )

    def count_created_by_date(self, date_from, date_to):
        """Return new user counts grouped by creation date."""
        start_dt, end_dt = aware_day_range(date_from, date_to)
        return (
            User.objects.filter(
                created_at__range=(start_dt, end_dt),
            )
            .annotate(created_date=TruncDate("created_at"))
            .values("created_date")
            .annotate(count=Count("user_id"))
            .order_by("created_date")
        )
