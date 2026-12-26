import datetime

from django import forms
from django.core.validators import RegexValidator
from django.utils import timezone

from .models import Cab, Destination, RideRequest, Student

phone_check = RegexValidator(r"^\d{10}$", "Enter a 10-digit phone number.")


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self):
        super().__init__(format="%Y-%m-%d")


class StudentForm(forms.ModelForm):
    phone = forms.CharField(validators=[phone_check])

    class Meta:
        model = Student
        fields = ["phone", "hostel"]


class RideRequestForm(forms.ModelForm):
    class Meta:
        model = RideRequest
        fields = ["destination", "date", "slot"]
        widgets = {"date": DateInput()}

    def __init__(self, *args, student, **kwargs):
        super().__init__(*args, **kwargs)
        self.student = student
        tomorrow = timezone.localdate() + datetime.timedelta(days=1)
        self.fields["date"].widget.attrs["min"] = tomorrow.isoformat()

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date <= timezone.localdate():
            raise forms.ValidationError("Choose a date after today.")
        return date

    def clean(self):
        data = super().clean()
        if all(data.get(f) for f in ("destination", "date", "slot")):
            clash = RideRequest.objects.filter(
                student=self.student, destination=data["destination"],
                date=data["date"], slot=data["slot"],
            ).exclude(status=RideRequest.Status.CANCELLED).exclude(pk=self.instance.pk)
            if clash.exists():
                self.add_error("date", "You already have a request for this trip.")
        return data


class CabForm(forms.ModelForm):
    class Meta:
        model = Cab
        fields = ["driver_name", "destination", "date", "slot", "seats"]
        widgets = {"date": DateInput()}


class DestinationForm(forms.ModelForm):
    class Meta:
        model = Destination
        fields = ["name", "fare"]

    def clean_fare(self):
        fare = self.cleaned_data["fare"]
        if fare < 0:
            raise forms.ValidationError("Fare cannot be negative.")
        return fare
