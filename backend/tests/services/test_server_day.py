"""TASK-77: the server counts calendar days in Syrian time, like the app."""

import datetime

from django.conf import settings
from django.utils import timezone


def test_server_time_zone_is_damascus():
    assert settings.TIME_ZONE == "Asia/Damascus"


def test_late_evening_utc_is_already_the_next_day_on_the_server():
    moment = datetime.datetime(2026, 12, 1, 21, 30, tzinfo=datetime.timezone.utc)

    assert timezone.localdate(moment) == datetime.date(2026, 12, 2)
