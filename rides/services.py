from decimal import ROUND_UP, Decimal

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import Cab, Destination, RideRequest

QUEUE_ORDER = ("student__admission_year", "timestamp", "id")


def waiting_queue():
    """Waiting requests, most senior first. Preview and dispatch both use this."""
    return (RideRequest.objects.filter(status=RideRequest.Status.WAITING)
            .select_related("student__user").order_by(*QUEUE_ORDER))


def open_cabs():
    return Cab.objects.filter(is_dispatched=False, date__gte=timezone.localdate())


def trip_of(obj):
    return (obj.destination_id, obj.date, obj.slot_id)


def preview_matches():
    """[(cab, riders)] for every open cab. Changes nothing."""
    queues = {}
    for ride in waiting_queue().filter(date__gte=timezone.localdate()):
        queues.setdefault(trip_of(ride), []).append(ride)
    cabs = open_cabs().select_related("destination", "slot").order_by("date", "slot_id", "id")
    return [(cab, queues.get(trip_of(cab), [])[:cab.seats]) for cab in cabs]


def dispatch_cab(cab_id):
    """Fill one cab. Returns (cab, riders), or (None, []) if nothing changed."""
    destination_id = Cab.objects.filter(pk=cab_id).values_list("destination_id", flat=True).first()
    with transaction.atomic():
        # A write that changes nothing, done first on purpose. PostgreSQL locks this
        # destination row and SQLite locks the database, so a second dispatch waits
        # here until we commit, then reads the queue without our riders.
        Destination.objects.filter(pk=destination_id).update(fare=F("fare"))

        cab = (open_cabs().select_for_update(of=("self",))
               .select_related("destination", "slot")
               .filter(pk=cab_id, destination_id=destination_id).first())
        if cab is None:
            return None, []

        # Row locks stop a student cancelling between this read and the update.
        riders = list(waiting_queue().select_for_update(of=("self",)).filter(
            destination_id=cab.destination_id, date=cab.date, slot_id=cab.slot_id,
        )[:cab.seats])
        if not riders:
            return None, []

        RideRequest.objects.filter(pk__in=[r.pk for r in riders]).update(
            status=RideRequest.Status.ASSIGNED, cab=cab)
        total = cab.destination.fare * cab.slot.excess_m
        cab.final_fare = (total / len(riders)).quantize(Decimal("0.01"), rounding=ROUND_UP)
        cab.is_dispatched = True
        cab.dispatched_at = timezone.now()
        cab.save(update_fields=["final_fare", "is_dispatched", "dispatched_at"])
    return cab, riders
