from django.db import migrations


def cancel(apps, schema_editor):
    RideRequest = apps.get_model("rides", "RideRequest")
    RideRequest.objects.filter(
        status="waiting", student__user__coordinator__isnull=False,
    ).update(status="cancelled")


class Migration(migrations.Migration):
    dependencies = [("rides", "0007_coordinator_group")]
    operations = [migrations.RunPython(cancel, migrations.RunPython.noop)]
