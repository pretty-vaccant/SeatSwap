from django.db import models
import datetime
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
    destination = models.ForeignKey(Destination, on_delete=models.CASCADE)
    slot = models.ForeignKey(TimeSlot,on_delete=models.CASCADE)
    date = models.DateField(default=datetime.date.today)
    year = models.IntegerField()
    id = models.AutoField(primary_key=True) # sequence number for ride requests, AutoField will gives incrimental integer vaues
    timestamp = models.DateTimeField(auto_now_add=True)


class Student(models.Model):
    name = models.CharField(max_length=200)
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    email = models.EmailField()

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

