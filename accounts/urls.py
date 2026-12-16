from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.IndustrialLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("password-change/", views.IndustrialPasswordChangeView.as_view(), name="password_change"),
    path("password-reset/", views.IndustrialPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", views.IndustrialPasswordResetDoneView.as_view(), name="password_reset_done"),
    path(
        "password-reset/confirm/<uidb64>/<token>/",
        views.IndustrialPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        views.IndustrialPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("users/", views.user_list_view, name="user_list"),
    path("users/new/", views.user_create_view, name="user_create"),
    path("users/<int:pk>/edit/", views.user_edit_view, name="user_edit"),
    path("settings/", views.system_settings_view, name="system_settings"),
]
