import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from dj_craft_tally.models import Activity, Feedback, FeedbackMedia, Project


@pytest.mark.django_db
def test_feedback_and_multiple_media(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    activity = Activity.objects.create(project=project, name="Glaze")
    feedback = Feedback.objects.create(project=project, notes="Nice finish")
    FeedbackMedia.objects.create(
        feedback=feedback,
        url="https://storage.example.com/bowl.jpg",
        caption="After firing",
    )
    FeedbackMedia.objects.create(
        feedback=feedback, url="https://storage.example.com/side.jpg"
    )
    activity_feedback = Feedback.objects.create(activity=activity)
    assert list(project.feedback.all()) == [feedback]
    assert list(activity.feedback.all()) == [activity_feedback]
    assert list(feedback.media.values_list("url", flat=True)) == [
        "https://storage.example.com/bowl.jpg",
        "https://storage.example.com/side.jpg",
    ]
    feedback_id = feedback.pk
    feedback.delete()
    assert not FeedbackMedia.objects.filter(feedback_id=feedback_id).exists()


@pytest.mark.django_db
def test_feedback_requires_exactly_one_target(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    activity = Activity.objects.create(project=project, name="Glaze")
    for feedback in (Feedback(), Feedback(project=project, activity=activity)):
        with pytest.raises(ValidationError):
            feedback.full_clean()
        with transaction.atomic(), pytest.raises(IntegrityError):
            feedback.save()


@pytest.mark.parametrize("url", ["not a URL", "ftp://example.com/file.jpg"])
def test_media_url_validation(workshop, url):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project)
    with pytest.raises(ValidationError):
        FeedbackMedia(feedback=feedback, url=url).full_clean()


@pytest.mark.django_db
def test_feedback_author_is_optional_and_survives_user_deletion(
    workshop, django_user_model
):
    author = django_user_model.objects.create_user(username="maker")
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project, author=author, notes="Finished")
    author.delete()
    feedback.refresh_from_db()
    assert feedback.author is None
    assert feedback.notes == "Finished"
    assert feedback.created_at is not None


@pytest.mark.django_db
def test_feedback_media_kind_defaults_to_image(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project)
    media = FeedbackMedia.objects.create(
        feedback=feedback, url="https://example.com/a.jpg"
    )
    assert media.kind == FeedbackMedia.Kind.IMAGE


@pytest.mark.django_db
def test_deleting_activity_removes_feedback_and_media(workshop):
    activity = Activity.objects.create(workshop=workshop, name="Fire")
    feedback = Feedback.objects.create(activity=activity, notes="Fired")
    media = FeedbackMedia.objects.create(
        feedback=feedback, url="https://example.com/a.jpg"
    )
    feedback_id, media_id = feedback.pk, media.pk
    activity.delete()
    assert not Feedback.objects.filter(pk=feedback_id).exists()
    assert not FeedbackMedia.objects.filter(pk=media_id).exists()
