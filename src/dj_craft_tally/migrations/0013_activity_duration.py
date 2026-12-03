from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("crafttally", "0012_feedback")]

    operations = [
        migrations.AddField(
            model_name="activity",
            name="duration_seconds",
            field=models.PositiveIntegerField(
                blank=True,
                null=True,
                help_text="Time spent on this activity, in seconds.",
            ),
        ),
    ]
