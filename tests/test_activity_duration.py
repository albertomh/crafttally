from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import RequestFactory

from dj_craft_tally.models import Activity


@pytest.mark.django_db
def test_time_range_and_duration_are_alternative_optional_representations(workshop):
    start = datetime(2026, 1, 1, 12, tzinfo=UTC)
    end = datetime(2026, 1, 1, 13, tzinfo=UTC)
    activity = Activity.objects.create(
        workshop=workshop, name="Make", occurred_at=start, started_at=start, ended_at=end
    )
    activity.refresh_from_db()
    assert (activity.started_at, activity.ended_at, activity.duration_seconds) == (
        start,
        end,
        3600,
    )
    activity.ended_at = start
    activity.save()
    assert activity.duration_seconds == 0
    activity.ended_at = None
    with pytest.raises(ValidationError, match="both a start and an end"):
        activity.save()
    activity.started_at, activity.ended_at = None, end
    with pytest.raises(ValidationError, match="both a start and an end"):
        activity.save()
    activity.started_at, activity.ended_at = end, start
    with pytest.raises(ValidationError, match="End time must not be before"):
        activity.save()
    activity.started_at, activity.ended_at = start, end.replace(tzinfo=None)
    with pytest.raises(ValidationError, match="same timezone format"):
        activity.save()
    activity.started_at, activity.ended_at, activity.duration_seconds = start, end, 42
    with pytest.raises(ValidationError, match="either a duration"):
        activity.save()
    activity.started_at = activity.ended_at = None
    activity.save()
    assert activity.occurred_at == start


@pytest.mark.django_db
def test_range_updates_recalculate_duration_and_partial_save(workshop):
    activity = Activity.objects.create(
        workshop=workshop,
        name="Make",
        started_at="2026-01-01T12:00:00Z",
        ended_at="2026-01-01T13:00:00.999999Z",
    )
    hour = 3600
    assert activity.duration_seconds == hour
    activity.refresh_from_db()
    activity.ended_at = datetime(2026, 1, 1, 14, tzinfo=UTC)
    activity.save(update_fields=["ended_at"])
    activity.refresh_from_db()
    assert activity.duration_seconds == 2 * hour
    activity.full_clean()
    with pytest.raises(ValidationError, match="timing through the model instance"):
        Activity.objects.filter(pk=activity.pk).update(duration_seconds=10)
    with pytest.raises(ValidationError, match="timing through the model instance"):
        Activity.objects.bulk_update([activity], ["ended_at"])


@pytest.mark.django_db
def test_range_uses_elapsed_time_across_daylight_saving(workshop):
    zone = ZoneInfo("Europe/London")
    activity = Activity.objects.create(
        workshop=workshop,
        name="Make",
        started_at=datetime(2026, 3, 29, 0, 30, tzinfo=zone),
        ended_at=datetime(2026, 3, 29, 2, 30, tzinfo=zone),
    )
    assert activity.duration_seconds == 60 * 60


@pytest.mark.django_db
def test_duration_is_optional_and_accepts_zero_and_positive_seconds(workshop):
    activity = Activity.objects.create(workshop=workshop, name="Make")
    assert activity.duration_seconds is None
    for value in (0, 3600):
        activity.duration_seconds = value
        activity.save()
        activity.refresh_from_db()
        assert activity.duration_seconds == value
    activity.duration_seconds = -1
    with pytest.raises(ValidationError):
        activity.save()


@pytest.mark.django_db
def test_admin_exposes_and_validates_duration(workshop):
    model_admin = admin.site._registry[Activity]
    request = RequestFactory().get("/")
    request.user = AnonymousUser()
    form_class = model_admin.get_form(request)
    assert "duration_seconds" in form_class.base_fields
    assert {"started_at", "ended_at"} <= form_class.base_fields.keys()
    seconds = 42
    form = form_class(
        data={"workshop": workshop.pk, "name": "Make", "duration_seconds": seconds}
    )
    assert form.is_valid(), form.errors
    assert form.save().duration_seconds == seconds
    form = form_class(
        data={
            "workshop": workshop.pk,
            "name": "Range",
            "started_at_0": "2026-01-01",
            "started_at_1": "12:00:00",
            "ended_at_0": "2026-01-01",
            "ended_at_1": "13:00:00",
        }
    )
    assert form.is_valid(), form.errors
    activity = form.save()
    assert activity.duration_seconds == 60 * 60
    data = form.data.copy()
    data["duration_seconds"] = activity.duration_seconds
    data["ended_at_1"] = "14:00:00"
    form = form_class(data=data, instance=activity)
    assert form.is_valid(), form.errors
    assert form.save().duration_seconds == 2 * 60 * 60
    form = form_class(
        data={"workshop": workshop.pk, "name": "Make", "duration_seconds": -1}
    )
    assert not form.is_valid()
    assert "duration_seconds" in form.errors
