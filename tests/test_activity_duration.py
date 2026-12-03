import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import RequestFactory

from dj_craft_tally.models import Activity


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
    seconds = 42
    form = form_class(
        data={"workshop": workshop.pk, "name": "Make", "duration_seconds": seconds}
    )
    assert form.is_valid(), form.errors
    assert form.save().duration_seconds == seconds
    form = form_class(
        data={"workshop": workshop.pk, "name": "Make", "duration_seconds": -1}
    )
    assert not form.is_valid()
    assert "duration_seconds" in form.errors
