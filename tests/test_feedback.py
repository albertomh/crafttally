import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from dj_craft_tally.models import Activity, Feedback, FeedbackMedia, Project


@pytest.mark.django_db
def test_feedback_and_multiple_media(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    activity = Activity.objects.create(project=project, name="Glaze")
    feedback = Feedback.objects.create(project=project, notes="Nice finish")
    media = FeedbackMedia.objects.create(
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
    assert str(media) == "After firing"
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


def test_media_url_validation(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project)
    with pytest.raises(ValidationError):
        FeedbackMedia(feedback=feedback, url="not a URL").full_clean()
