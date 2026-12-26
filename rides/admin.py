from django.contrib import admin

from .models import Cab, Coordinator, Destination, RideRequest, Student, TimeSlot

# Only superusers reach the admin. Coordinators use the panel.
admin.site.has_permission = lambda request: request.user.is_active and request.user.is_superuser


@admin.action(description="Cancel selected waiting requests")
def cancel_waiting(modeladmin, request, queryset):
    count = queryset.filter(status=RideRequest.Status.WAITING).update(
        status=RideRequest.Status.CANCELLED)
    modeladmin.message_user(request, f"{count} request(s) cancelled.")


@admin.register(RideRequest)
class RideRequestAdmin(admin.ModelAdmin):
    list_display = ["student", "destination", "date", "slot", "status", "cab", "timestamp"]
    list_filter = ["status", "destination", "slot", "date"]
    list_select_related = ["student__user", "destination", "slot", "cab__destination", "cab__slot"]
    search_fields = ["student__user__email"]
    actions = [cancel_waiting]


@admin.register(Cab)
class CabAdmin(admin.ModelAdmin):
    list_display = ["driver_name", "destination", "date", "slot", "seats", "is_dispatched"]
    list_filter = ["is_dispatched", "destination", "date"]
    list_select_related = ["destination", "slot"]


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["user", "admission_year", "hostel", "phone"]
    list_select_related = ["user"]
    search_fields = ["user__email"]


admin.site.register([TimeSlot, Destination, Coordinator])
