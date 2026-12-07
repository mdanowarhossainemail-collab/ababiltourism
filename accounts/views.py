from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from core.models import ActivityLog
from .decorators import admin_required
from .forms import AgencyUserCreateForm, AgencyUserUpdateForm, LoginForm
from .models import User


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"]
        password = form.cleaned_data["password"]
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)
            user.last_login_ip = getattr(request, "client_ip", None)
            user.save(update_fields=["last_login_ip"])
            ActivityLog.log(user, "login", "User logged in", getattr(request, "client_ip", None))
            return redirect(request.GET.get("next") or "core:dashboard")
        messages.error(request, "Invalid username or password.")
    return render(request, "accounts/login.html", {"form": form})


@login_required
def logout_view(request):
    ActivityLog.log(request.user, "logout", "User logged out", getattr(request, "client_ip", None))
    logout(request)
    return redirect("accounts:login")


@admin_required
def user_list(request):
    users = User.objects.all().order_by("-date_joined")
    return render(request, "accounts/user_list.html", {"users": users})


@admin_required
def user_create(request):
    form = AgencyUserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        ActivityLog.log(request.user, "user_created", f"Created user {user.username}", getattr(request, "client_ip", None))
        messages.success(request, f"User '{user.username}' created successfully.")
        return redirect("accounts:user_list")
    return render(request, "accounts/user_form.html", {"form": form, "title": "Add New User"})


@admin_required
def user_update(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    form = AgencyUserUpdateForm(request.POST or None, instance=user_obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        ActivityLog.log(request.user, "user_updated", f"Updated user {user_obj.username}", getattr(request, "client_ip", None))
        messages.success(request, f"User '{user_obj.username}' updated successfully.")
        return redirect("accounts:user_list")
    return render(request, "accounts/user_form.html", {"form": form, "title": f"Edit {user_obj.username}"})


@admin_required
def user_delete(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        username = user_obj.username
        if user_obj != request.user:
            user_obj.delete()
            ActivityLog.log(request.user, "user_deleted", f"Deleted user {username}", getattr(request, "client_ip", None))
            messages.success(request, f"User '{username}' deleted.")
        else:
            messages.error(request, "You cannot delete your own account.")
        return redirect("accounts:user_list")
    return render(request, "accounts/user_confirm_delete.html", {"user_obj": user_obj})


@admin_required
def user_reset_password(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        new_password = request.POST.get("new_password")
        if new_password:
            user_obj.password = make_password(new_password)
            user_obj.save(update_fields=["password"])
            messages.success(request, f"Password reset for '{user_obj.username}'.")
            ActivityLog.log(request.user, "password_reset", f"Reset password for {user_obj.username}", getattr(request, "client_ip", None))
        return redirect("accounts:user_list")
    return render(request, "accounts/user_reset_password.html", {"user_obj": user_obj})
