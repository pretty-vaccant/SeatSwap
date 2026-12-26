from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, F, OuterRef, Prefetch, ProtectedError, Q, Sum, Window
from django.db.models.functions import RowNumber
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CabForm, DestinationForm, RideRequestForm, StudentForm
from .models import Cab, Destination, RideRequest, Student
from .permissions import coordinator_required, student_required
from .services import (QUEUE_ORDER, dispatch_cab, open_cabs,
                       preview_matches, trip_of)

WAITING = RideRequest.Status.WAITING
ASSIGNED = RideRequest.Status.ASSIGNED


def home(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if request.user.has_perm("rides.change_cab"):
        return redirect("dashboard")
    return redirect("trip_board")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    return render(request, "rides/login.html")


@login_required
def profile(request):
    if request.user.has_perm("rides.change_cab"):
        return redirect("dashboard")
    student = Student.objects.filter(user=request.user).first() or Student(user=request.user)
    form = StudentForm(request.POST or None, instance=student)
    if form.is_valid():
        form.save()
        messages.success(request, "Profile saved.")
        next_url = request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
            return redirect(next_url)
        return redirect("trip_board")
    return render(request, "rides/form.html", {"form": form, "title": "Your details"})


# Student pages

@student_required
def trip_board(request):
    today = timezone.localdate()
    trips = {}

    def trip(destination, date, slot):
        return trips.setdefault((date, slot, destination),
                                {"destination": destination, "date": date, "slot": slot,
                                 "days": (date - today).days,
                                 "waiting": 0, "cabs": []})

    cabs = (Cab.objects.filter(date__gte=today).select_related("destination", "slot")
            .annotate(filled=Count("requests", filter=Q(requests__status=ASSIGNED))))
    for cab in cabs:
        cab.dots = [i < cab.filled for i in range(cab.seats)]
        trip(cab.destination.name, cab.date, cab.slot.slot)["cabs"].append(cab)
    waiting = (RideRequest.objects.filter(status=WAITING, date__gte=today)
               .values("destination__name", "date", "slot__slot").annotate(n=Count("id")))
    for row in waiting:
        trip(row["destination__name"], row["date"], row["slot__slot"])["waiting"] = row["n"]
    return render(request, "rides/trip_board.html", {"trips": [trips[k] for k in sorted(trips)]})


@student_required
def new_request(request):
    form = RideRequestForm(request.POST or None, student=request.student)
    if form.is_valid():
        ride = form.save(commit=False)
        ride.student = request.student
        try:
            with transaction.atomic():
                ride.save()
        except IntegrityError:  # double click: the database constraint caught it
            form.add_error("date", "You already have a request for this trip.")
        else:
            messages.success(request, "Request added to the queue.")
            return redirect("my_requests")
    return render(request, "rides/form.html", {"form": form, "title": "New request"})


@student_required
def my_requests(request):
    rides = list(request.student.requests.select_related("destination", "slot")
                 .order_by("-date", "-timestamp"))
    wanted = Q()
    for ride in rides:
        if ride.status == WAITING:
            wanted |= Q(destination_id=ride.destination_id, date=ride.date, slot_id=ride.slot_id)
    if wanted:
        partition = [F("destination_id"), F("date"), F("slot_id")]
        queue = RideRequest.objects.filter(wanted, status=WAITING).annotate(
            position=Window(RowNumber(), partition_by=partition,
                            order_by=[F(f).asc() for f in QUEUE_ORDER]),
            total=Window(Count("id"), partition_by=partition),
        )
        places = {r.pk: (r.position, r.total) for r in queue}
        for ride in rides:
            if ride.pk in places:
                ride.position, ride.total = places[ride.pk]
                ride.progress = round(100 * (ride.total - ride.position + 1) / ride.total)
    return render(request, "rides/my_requests.html", {"rides": rides})


def own_waiting_request(request, pk):
    # Filtering by the student means someone else's ID gives a 404.
    return get_object_or_404(RideRequest, pk=pk, student=request.student, status=WAITING)


@student_required
def edit_request(request, pk):
    ride = own_waiting_request(request, pk)
    old_trip = trip_of(ride)
    form = RideRequestForm(request.POST or None, instance=ride, student=request.student)
    if form.is_valid():
        ride = form.save(commit=False)
        changes = {"destination": ride.destination, "date": ride.date, "slot": ride.slot}
        if trip_of(ride) != old_trip:
            changes["timestamp"] = timezone.now()
        try:
            with transaction.atomic():
                # Only updates if still waiting, so a dispatch is never overwritten.
                updated = RideRequest.objects.filter(pk=pk, status=WAITING).update(**changes)
        except IntegrityError:
            form.add_error("date", "You already have a request for this trip.")
        else:
            if updated:
                messages.success(request, "Request updated.")
            else:
                messages.error(request, "This request is no longer waiting.")
            return redirect("my_requests")
    return render(request, "rides/form.html", {"form": form, "title": "Edit request"})


@student_required
def cancel_request(request, pk):
    ride = own_waiting_request(request, pk)
    if request.method == "POST":
        if RideRequest.objects.filter(pk=pk, status=WAITING).update(
                status=RideRequest.Status.CANCELLED):
            messages.success(request, "Request cancelled.")
        else:
            messages.error(request, "This request is no longer waiting.")
        return redirect("my_requests")
    return render(request, "rides/confirm.html",
                  {"title": "Cancel request?", "detail": f"{ride.destination}, {ride.date:%d %b}, {ride.slot}",
                   "button": "Cancel request", "back": "my_requests"})


@student_required
def my_cab(request):
    mates = RideRequest.objects.filter(status=ASSIGNED).select_related("student__user")
    rides = (request.student.requests.filter(status=ASSIGNED, date__gte=timezone.localdate())
             .select_related("cab__destination", "cab__slot")
             .prefetch_related(Prefetch("cab__requests", queryset=mates, to_attr="riders"))
             .order_by("date"))
    return render(request, "rides/my_cab.html", {"rides": rides})


# Coordinator panel

@coordinator_required
def dashboard(request):
    today = timezone.localdate()
    waiting = RideRequest.objects.filter(status=WAITING, date__gte=today)
    by_trip = ("destination__name", "date", "slot__slot")
    has_cab = open_cabs().filter(destination=OuterRef("destination"),
                                 date=OuterRef("date"), slot=OuterRef("slot"))
    return render(request, "rides/dashboard.html", {
        "waiting": waiting.values(*by_trip).annotate(n=Count("id")).order_by("date", *by_trip),
        "uncovered": waiting.filter(~Exists(has_cab)).values(*by_trip)
                            .annotate(n=Count("id")).order_by("date", *by_trip),
        "dispatched_today": Cab.objects.filter(dispatched_at__date=today).count(),
        "free_seats": open_cabs().aggregate(n=Sum("seats"))["n"] or 0,
    })


@coordinator_required
def matches(request):
    return render(request, "rides/matches.html", {"matches": preview_matches()})


@require_POST
@coordinator_required
def dispatch(request, pk):
    cab, riders = dispatch_cab(pk)
    if cab is None:
        messages.error(request, "Nothing changed: nobody is waiting, or the cab is not open.")
    else:
        messages.success(request, f"Dispatched with {len(riders)} rider(s).")
    return redirect("matches")


@coordinator_required
def cab_list(request):
    cabs = Cab.objects.select_related("destination", "slot").order_by("is_dispatched", "date", "id")
    return render(request, "rides/cab_list.html", {"cabs": cabs})


@coordinator_required
def cab_form(request, pk=None):
    # Dispatched cabs are history, so they cannot be edited.
    cab = get_object_or_404(Cab, pk=pk, is_dispatched=False) if pk else None
    form = CabForm(request.POST or None, instance=cab)
    if form.is_valid():
        if pk:
            # Guard against a dispatch that happened while the form was open.
            updated = Cab.objects.filter(pk=pk, is_dispatched=False).update(**form.cleaned_data)
            if not updated:
                messages.error(request, "This cab was already dispatched.")
                return redirect("cab_list")
        else:
            form.save()
        messages.success(request, "Cab saved.")
        return redirect("cab_list")
    return render(request, "rides/form.html",
                  {"form": form, "title": "Edit cab" if pk else "Add cab"})


@coordinator_required
def destination_list(request):
    return render(request, "rides/destination_list.html",
                  {"destinations": Destination.objects.order_by("name")})


@coordinator_required
def destination_form(request, pk=None):
    destination = get_object_or_404(Destination, pk=pk) if pk else None
    form = DestinationForm(request.POST or None, instance=destination)
    if form.is_valid():
        form.save()
        messages.success(request, "Destination saved.")
        return redirect("destination_list")
    return render(request, "rides/form.html",
                  {"form": form, "title": "Edit destination" if pk else "Add destination"})


def delete_object(request, obj, back):
    if request.method == "POST":
        try:
            obj.delete()
            messages.success(request, "Deleted.")
        except ProtectedError:
            messages.error(request, "Cannot delete: cabs or requests still use it.")
        return redirect(back)
    return render(request, "rides/confirm.html",
                  {"title": "Delete?", "detail": obj, "button": "Delete", "back": back})


@coordinator_required
def cab_delete(request, pk):
    return delete_object(request, get_object_or_404(Cab, pk=pk), "cab_list")


@coordinator_required
def destination_delete(request, pk):
    return delete_object(request, get_object_or_404(Destination, pk=pk), "destination_list")
