import datetime
import json

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from rides.models import Cab, Destination, TimeSlot


class Command(BaseCommand):
    help = "Load cabs from a JSON file"

    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, **options):
        created_count = duplicate_count = skipped_count = 0

        try:
            with open(options["path"], encoding="utf-8-sig") as f:
                rows = json.load(f)
        except (OSError, ValueError) as e:
            raise CommandError(f"Cannot read file: {e}")

        if not isinstance(rows, list):
            raise CommandError("JSON file must contain a list of cabs")

        for line_no, row in enumerate(rows, start=1):
            try:
                created = self.load_row(row)
            except (ValueError, KeyError, TypeError, AttributeError,
                    Destination.DoesNotExist, Destination.MultipleObjectsReturned,
                    TimeSlot.DoesNotExist, TimeSlot.MultipleObjectsReturned,
                    Cab.MultipleObjectsReturned) as e:
                self.stderr.write(f"Row {line_no} skipped: {e}")
                skipped_count += 1
                continue

            if created:
                created_count += 1
            else:
                duplicate_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"{created_count} created, {duplicate_count} duplicate, {skipped_count} skipped"
        ))

    def load_row(self, row):
        destination = Destination.objects.get(name__iexact=row["destination"].strip())
        slot = TimeSlot.objects.get(slot__iexact=row["slot"].strip())
        date = datetime.date.fromisoformat(row["date"].strip())
        seats = int(row["seats"])
        driver_name = row["driver_name"].strip().lower()

        if date < timezone.localdate():
            raise ValueError(f"date {date} is in the past")
        if seats < 1:
            raise ValueError("seats must be at least 1")
        if not driver_name:
            raise ValueError("driver_name is empty")

        cab, created = Cab.objects.get_or_create(
            destination=destination,
            slot=slot,
            date=date,
            driver_name__iexact=driver_name,
            defaults={"driver_name": driver_name, "seats": seats},
        )
        return created
