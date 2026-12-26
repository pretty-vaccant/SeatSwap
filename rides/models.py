import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


def not_past(value):
    if value < timezone.localdate():
        raise ValidationError("Date cannot be in the past.")


# f2026XXXX@... -> 2026. Only first degree ("f") emails are handled.
STUDENT_EMAIL = re.compile(r"^f(20\d{2})\d+@", re.IGNORECASE)


def admission_year_from_email(email):
    match = STUDENT_EMAIL.match(email)
    if not match:
        raise ValidationError("Only f20XX student emails can register as students.")
    return int(match.group(1))


class Destination(models.Model):
    name = models.CharField(max_length=200)
    fare = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    class Meta:
        constraints = [models.UniqueConstraint(Lower("name"), name="unique_destination_name")]

    def clean(self):
        self.name = self.name.strip()

    def __str__(self):
        return self.name


class TimeSlot(models.Model):
    slot = models.CharField(max_length=200)
    excess_m = models.DecimalField(max_digits=4, decimal_places=2, default=1)

    class Meta:
        constraints = [models.UniqueConstraint(Lower("slot"), name="unique_timeslot_slot")]

    def clean(self):
        self.slot = self.slot.strip()

    def __str__(self):
        return self.slot


class Student(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    hostel = models.CharField(max_length=50)
    phone = models.CharField(max_length=10)
    admission_year = models.PositiveIntegerField(editable=False)

    def save(self, *args, **kwargs):
        self.admission_year = admission_year_from_email(self.user.email)
        super().save(*args, **kwargs)

    def clean(self):
        # Shows a form error (e.g. in the admin) instead of a crash in save()
        if self.user_id:
            admission_year_from_email(self.user.email)

    def study_year(self):
        today = timezone.localdate()
        academic_year = today.year if today.month >= 8 else today.year - 1
        return academic_year - self.admission_year + 1

    def __str__(self):
        return self.user.email

class Coordinator(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=10, blank=True)

    def __str__(self):
        return self.user.email

class Cab(models.Model):
    driver_name = models.CharField(max_length=200)
    destination = models.ForeignKey(Destination, on_delete=models.PROTECT)
    slot = models.ForeignKey(TimeSlot, on_delete=models.PROTECT)
    date = models.DateField(validators=[not_past])
    seats = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    final_fare = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    is_dispatched = models.BooleanField(default=False)
    dispatched_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                "destination", "slot", "date", Lower("driver_name"),
                name="unique_cab_per_driver_per_trip",
            ),
        ]

    def __str__(self):
        return f"{self.driver_name}: {self.destination}, {self.date}, {self.slot}"


class RideRequest(models.Model):
    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        ASSIGNED = "assigned", "Assigned"
        CANCELLED = "cancelled", "Cancelled"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="requests")
    cab = models.ForeignKey(
        Cab, null=True, blank=True, on_delete=models.PROTECT, related_name="requests"
    )
    destination = models.ForeignKey(Destination, on_delete=models.PROTECT)
    slot = models.ForeignKey(TimeSlot, on_delete=models.PROTECT)
    date = models.DateField(validators=[not_past])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "destination", "date", "slot"],
                condition=models.Q(status="waiting"),
                name="one_waiting_request_per_trip",
            ),
        ]
        indexes = [models.Index(fields=["destination", "date", "slot", "status"])]
