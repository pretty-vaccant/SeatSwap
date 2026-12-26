from functools import wraps
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import redirect
from django.urls import reverse

from .models import Student


def student_required(view):
    """Logged in, not a coordinator, and profile filled in."""
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.has_perm("rides.change_cab"):
            return redirect("dashboard")
        request.student = Student.objects.filter(user=request.user).first()
        if request.student is None:
            query = urlencode({"next": request.get_full_path()})
            return redirect(f"{reverse('profile')}?{query}")
        return view(request, *args, **kwargs)
    return wrapper


def coordinator_required(view):
    # Logged out: sent to login. Logged in without the group permission: 403.
    return login_required(permission_required("rides.change_cab", raise_exception=True)(view))
