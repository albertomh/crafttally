from http import HTTPStatus

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction

from dj_craft_tally.models import Activity, Feedback, FeedbackMedia, Project


@pytest.mark.django_db
def test_feedback_and_multiple_media(workshop, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    project = Project.objects.create(workshop=workshop, name="Bowl")
    activity = Activity.objects.create(project=project, name="Glaze")
    feedback = Feedback.objects.create(project=project, notes="Nice finish")
    for name in ("bowl.jpg", "side.jpg"):
        FeedbackMedia.objects.create(
            feedback=feedback, file=SimpleUploadedFile(name, b"image")
        )
    activity_feedback = Feedback.objects.create(activity=activity)
    assert list(project.feedback.all()) == [feedback]
    assert list(activity.feedback.all()) == [activity_feedback]
    assert {media.file.name.rsplit("/", 1)[-1] for media in feedback.media.all()} == {
        "bowl.jpg",
        "side.jpg",
    }


@pytest.mark.django_db
def test_feedback_requires_exactly_one_target(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    activity = Activity.objects.create(project=project, name="Glaze")
    for feedback in (Feedback(), Feedback(project=project, activity=activity)):
        with pytest.raises(ValidationError):
            feedback.full_clean()
        with transaction.atomic(), pytest.raises(IntegrityError):
            feedback.save()


@pytest.mark.django_db
def test_feedback_media_requires_file(workshop):
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project)
    with pytest.raises(ValidationError):
        FeedbackMedia(feedback=feedback).full_clean()


@pytest.mark.django_db
def test_feedback_recorded_by_is_optional_and_survives_user_deletion(
    workshop, django_user_model
):
    recorded_by = django_user_model.objects.create_user(username="maker")
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(
        project=project, recorded_by=recorded_by, notes="Finished"
    )
    recorded_by.delete()
    feedback.refresh_from_db()
    assert feedback.recorded_by is None
    assert feedback.notes == "Finished"
    assert feedback.created_at is not None


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"\x89PNG\r\n\x1a\nrest", "image/png"),
        (b"\xff\xd8\xffrest", "image/jpeg"),
        (b"GIF87arest", "image/gif"),
        (b"GIF89arest", "image/gif"),
        (b"RIFF1234WEBPrest", "image/webp"),
        (b"%PDF-1.7", "application/pdf"),
        (b"not an image", ""),
    ],
)
def test_feedback_media_sniffs_uploaded_content(
    workshop, settings, tmp_path, data, expected
):
    settings.MEDIA_ROOT = tmp_path
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project)
    upload = SimpleUploadedFile("misleading.jpg", data, content_type="image/jpeg")
    media = FeedbackMedia.objects.create(feedback=feedback, file=upload)
    media.refresh_from_db()
    assert media.content_type == expected
    assert media.file.read() == data
    media.file.close()


@pytest.mark.django_db
def test_feedback_media_replacement_and_removal(workshop, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    project = Project.objects.create(workshop=workshop, name="Bowl")
    feedback = Feedback.objects.create(project=project)
    media = FeedbackMedia.objects.create(
        feedback=feedback, file=SimpleUploadedFile("a.png", b"\x89PNG\r\n\x1a\n")
    )
    media.file = SimpleUploadedFile("b.pdf", b"%PDF-1.7")
    media.save(update_fields=["file"])
    media.refresh_from_db()
    assert media.content_type == "application/pdf"
    media.file = None
    media.save(update_fields=["file"])
    media.refresh_from_db()
    assert media.content_type == ""


@pytest.mark.django_db
@pytest.mark.parametrize("target_type", ["project", "activity"])
def test_deleting_target_removes_feedback_and_media(
    workshop, target_type, settings, tmp_path
):
    settings.MEDIA_ROOT = tmp_path
    if target_type == "project":
        target = Project.objects.create(workshop=workshop, name="Bowl")
    else:
        target = Activity.objects.create(workshop=workshop, name="Fire")
    feedback = Feedback.objects.create(**{target_type: target}, notes="Finished")
    media = FeedbackMedia.objects.create(
        feedback=feedback, file=SimpleUploadedFile("a.jpg", b"file")
    )
    feedback_id, media_id = feedback.pk, media.pk
    target.delete()
    assert not Feedback.objects.filter(pk=feedback_id).exists()
    assert not FeedbackMedia.objects.filter(pk=media_id).exists()


@pytest.mark.django_db
def test_feedback_media_uses_host_storage(workshop, settings):
    settings.STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    }
    feedback = Feedback.objects.create(
        project=Project.objects.create(workshop=workshop, name="Bowl")
    )
    media = FeedbackMedia.objects.create(
        feedback=feedback, file=SimpleUploadedFile("photo.png", b"\x89PNG\r\n\x1a\n")
    )
    assert media.file.storage.exists(media.file.name)
    assert media.file.read() == b"\x89PNG\r\n\x1a\n"
    media.file.close()


@pytest.mark.django_db
def test_feedback_admin_creates_notes_with_media(
    client, workshop, django_user_model, settings, tmp_path
):
    settings.MEDIA_ROOT = tmp_path
    settings.ROOT_URLCONF = "tests.admin_urls"
    settings.ALLOWED_HOSTS = ["testserver"]
    admin = django_user_model.objects.create_superuser(username="admin", password="test")
    project = Project.objects.create(workshop=workshop, name="Bowl")
    client.force_login(admin)
    response = client.post(
        "/admin/crafttally/feedback/add/",
        {
            "project": str(project.pk),
            "notes": "Check the glaze",
            "media-TOTAL_FORMS": "1",
            "media-INITIAL_FORMS": "0",
            "media-MIN_NUM_FORMS": "0",
            "media-MAX_NUM_FORMS": "1000",
            "media-0-file": SimpleUploadedFile("glaze.png", b"\x89PNG\r\n\x1a\n"),
            "_save": "Save",
        },
    )
    assert response.status_code == HTTPStatus.FOUND
    feedback = project.feedback.get()
    assert feedback.recorded_by == admin
    assert feedback.notes == "Check the glaze"
    assert feedback.media.get().content_type == "image/png"
