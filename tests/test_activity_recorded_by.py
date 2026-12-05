"""Optional activity attribution works with the host project's user model."""

import pytest
from django.contrib import admin
from django.test import RequestFactory

from dj_craft_tally.models import Activity


@pytest.mark.django_db
def test_activity_recorded_by_is_optional(workshop):
    activity = Activity.objects.create(workshop=workshop, name="Shape")
    assert activity.recorded_by is None


@pytest.mark.django_db
def test_activity_survives_recorded_by_deletion(workshop, django_user_model):
    recorded_by = django_user_model.objects.create_user(username="maker")
    activity = Activity.objects.create(
        workshop=workshop, name="Shape", recorded_by=recorded_by
    )
    assert list(recorded_by.craft_activities.all()) == [activity]
    recorded_by.delete()
    activity.refresh_from_db()
    assert activity.recorded_by is None


@pytest.mark.django_db
def test_admin_attributes_new_activities_and_preserves_recorded_by(
    workshop, django_user_model
):
    recorded_by = django_user_model.objects.create_user(username="maker")
    editor = django_user_model.objects.create_user(username="editor")
    request = RequestFactory().post("/")
    request.user = recorded_by
    model_admin = admin.site._registry[Activity]
    assert "recorded_by" in model_admin.get_readonly_fields(request)
    activity = Activity(workshop=workshop, name="Shape")
    model_admin.save_model(request, activity, form=None, change=False)
    activity.refresh_from_db()
    assert activity.recorded_by == recorded_by
    request.user = editor
    activity.name = "Shape bowls"
    model_admin.save_model(request, activity, form=None, change=True)
    activity.refresh_from_db()
    assert activity.recorded_by == recorded_by

    legacy = Activity.objects.create(workshop=workshop, name="Legacy")
    model_admin.save_model(request, legacy, form=None, change=True)
    legacy.refresh_from_db()
    assert legacy.recorded_by is None
