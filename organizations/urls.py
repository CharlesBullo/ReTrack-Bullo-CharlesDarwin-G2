from django.urls import path

from . import views

app_name = "organizations"

urlpatterns = [
    path("groups/", views.org_list, name="list"),
    path("groups/new/", views.org_create, name="create"),
    path("groups/join/", views.org_join, name="join"),
    path("groups/<slug:slug>/", views.org_detail, name="detail"),
    path("groups/<slug:slug>/leave/", views.org_leave, name="leave"),
    path("groups/<slug:slug>/reset-code/", views.org_reset_code, name="reset_code"),
]