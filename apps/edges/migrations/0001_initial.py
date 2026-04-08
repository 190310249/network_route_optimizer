import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("nodes", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Edge",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("latency", models.FloatField(help_text="Link latency in milliseconds. Must be > 0.")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("source", models.ForeignKey(
                    db_index=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="outgoing_edges",
                    to="nodes.node",
                )),
                ("destination", models.ForeignKey(
                    db_index=True,
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="incoming_edges",
                    to="nodes.node",
                )),
                ("created_by", models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="edges",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "ordering": ["id"],
            },
        ),
        migrations.AlterUniqueTogether(
            name="edge",
            unique_together={("source", "destination")},
        ),
    ]
