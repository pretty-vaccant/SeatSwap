from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/login/", views.login_view, name="login"),
    path("profile/", views.profile, name="profile"),
    path("trips/", views.trip_board, name="trip_board"),
    path("requests/", views.my_requests, name="my_requests"),
    path("requests/new/", views.new_request, name="new_request"),
    path("requests/<int:pk>/edit/", views.edit_request, name="edit_request"),
    path("requests/<int:pk>/cancel/", views.cancel_request, name="cancel_request"),
    path("my-cab/", views.my_cab, name="my_cab"),
    path("panel/", views.dashboard, name="dashboard"),
    path("panel/matches/", views.matches, name="matches"),
    path("panel/dispatch/<int:pk>/", views.dispatch, name="dispatch"),
    path("panel/cabs/", views.cab_list, name="cab_list"),
    path("panel/cabs/add/", views.cab_form, name="cab_add"),
    path("panel/cabs/<int:pk>/edit/", views.cab_form, name="cab_edit"),
    path("panel/cabs/<int:pk>/delete/", views.cab_delete, name="cab_delete"),
    path("panel/destinations/", views.destination_list, name="destination_list"),
    path("panel/destinations/add/", views.destination_form, name="destination_add"),
    path("panel/destinations/<int:pk>/edit/", views.destination_form, name="destination_edit"),
    path("panel/destinations/<int:pk>/delete/", views.destination_delete, name="destination_delete"),
]
