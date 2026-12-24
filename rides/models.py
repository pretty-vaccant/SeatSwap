from django.db import models
import datetime
from django.db.models.functions import Lower
# Create your models here.

class Destination(models.Model):
    fare = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    name = models.CharField(max_length=200)
    def __str__(self):
        return self.name


class TimeSlot(models.Model):
    slot = models.CharField(max_length=200)
    excess_m = models.DecimalField(max_digits=4, decimal_places=2, default=1.00)
    def __str__(self):
        return self.slot


class RideRequest(models.Model):
    name = models.CharField(max_length=200)
    Student = models.ForeignKey('Student', on_delete=models.CASCADE)
    Cab = models.ForeignKey('Cab',default=None, on_delete=models.CASCADE)
    destination = models.ForeignKey(Destination, on_delete=models.CASCADE)
    slot = models.ForeignKey(TimeSlot,on_delete=models.CASCADE)
    date = models.DateField(default=datetime.date.today)
    year = models.IntegerField()
    id = models.AutoField(primary_key=True) # sequence number for ride requests, AutoField will gives incrimental integer vaues
    timestamp = models.DateTimeField(auto_now_add=True)


from django.conf import settings
from django.db import models
from django.utils import timezone


class Student(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    hostel = models.CharField(max_length=50)
    phone = models.CharField(max_length=10)
    admission_year = models.PositiveIntegerField(editable=False)

    def save(self, *args, **kwargs):
        # f2026XXXX@... -> 2026
        self.admission_year = int(self.user.email[1:5])
        super().save(*args, **kwargs)

    def study_year(self):
        today = timezone.localdate()
        academic_year = today.year if today.month >= 8 else today.year - 1
        return academic_year - self.admission_year + 1

    def __str__(self):
        return self.user.email

class Coordinator(models.Model):
    name = models.CharField(max_length=200)
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    email = models.EmailField()

class Cab(models.Model):
    final_fare = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    id = models.AutoField(primary_key=True) #for indexing the cab in url
    driver_name = models.CharField(max_length=200)
    destination = models.ForeignKey(Destination, on_delete=models.CASCADE)
    slot = models.ForeignKey(TimeSlot,on_delete=models.CASCADE)
    date = models.DateField(default=datetime.date.today)
    seats = models.IntegerField()
    student_list = models.ManyToManyField(Student, blank=True)
    is_dispatched = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                "destination", "slot", "date", Lower("driver_name"),
                name="unique_cab_per_driver_per_trip",
            ),
        ]
