from django.contrib import admin
from .models import RideRequest, TimeSlot, Destination, Cab, Student, Coordinator
# Register your models here.
admin.site.register(RideRequest)
admin.site.register(TimeSlot)
admin.site.register(Destination)
admin.site.register(Cab)
admin.site.register(Student)
admin.site.register(Coordinator)
