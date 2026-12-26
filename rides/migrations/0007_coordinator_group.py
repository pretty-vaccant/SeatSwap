from django.apps import apps as global_apps
from django.contrib.auth.management import create_permissions
from django.db import migrations


def make_group(apps, schema_editor):
    # Permissions are normally created after migrate, so create them now.
    create_permissions(global_apps.get_app_config("rides"), verbosity=0,
                       using=schema_editor.connection.alias)
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    Coordinator = apps.get_model("rides", "Coordinator")
    group, _ = Group.objects.get_or_create(name="Coordinators")
    group.permissions.set(Permission.objects.filter(
        content_type__app_label="rides", content_type__model__in=["cab", "destination"]))
    for coordinator in Coordinator.objects.all():
        coordinator.user.groups.add(group.pk)


class Migration(migrations.Migration):
    dependencies = [("rides", "0006_cab_dispatched_at")]
    operations = [migrations.RunPython(make_group, migrations.RunPython.noop)]
