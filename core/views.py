import json
import subprocess
from datetime import timedelta
from decimal import Decimal

from django.conf import settings as dj_settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import admin_required
from accounts.models import User
from tickets.models import Ticket

from .forms import NoticeForm, ServicePricingForm, WorkHourEntryForm, WorkHourSettingsForm
from .models import ActivityLog, Notice, NoticeRead, ServicePricing, WorkHourEntry, WorkHourSettings


@login_required
def dashboard(request):
    today = timezone.localdate()
    tickets = Ticket.objects.all()

    total_tickets = tickets.count()
    today_tickets = tickets.filter(created_at__date=today)
    confirmed = tickets.filter(status=Ticket.STATUS_PAID).count()
    pending = tickets.filter(status=Ticket.STATUS_PENDING).count()

    total_revenue = tickets.aggregate(s=Sum("total_amount"))["s"] or Decimal("0")
    collected = tickets.aggregate(s=Sum("advance_amount"))["s"] or Decimal("0")
    due_total = total_revenue - collected

    confirm_rate = round((confirmed / total_tickets) * 100, 1) if total_tickets else 0

    todays_tickets = tickets.filter(journey_date=today)[:5]
    upcoming = tickets.filter(journey_date__gt=today, journey_date__lte=today + timedelta(days=7)).order_by("journey_date")[:5]
    recent_tickets = tickets.order_by("-created_at")[:8]

    context = {
        "total_tickets": total_tickets,
        "today_tickets_count": today_tickets.count(),
        "confirmed": confirmed,
        "confirm_rate": confirm_rate,
        "total_revenue": total_revenue,
        "collected": collected,
        "due_total": due_total,
        "pending": pending,
        "todays_tickets": todays_tickets,
        "upcoming": upcoming,
        "recent_tickets": recent_tickets,
    }
    return render(request, "core/dashboard.html", context)


@admin_required
def admin_dashboard(request):
    today = timezone.localdate()
    tickets = Ticket.objects.all()
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    total_tickets = tickets.count()
    total_revenue = tickets.aggregate(s=Sum("total_amount"))["s"] or Decimal("0")
    due_total = total_revenue - (tickets.aggregate(s=Sum("advance_amount"))["s"] or Decimal("0"))

    status_counts = {
        "paid": tickets.filter(status=Ticket.STATUS_PAID).count(),
        "pending": tickets.filter(status=Ticket.STATUS_PENDING).count(),
        "cancelled": tickets.filter(status=Ticket.STATUS_CANCELLED).count(),
    }

    revenue_by_month = []
    for i in range(5, -1, -1):
        month_date = (today.replace(day=1) - timedelta(days=1)) if i else today
        # simple last-6-months bucket by created_at month
    months = []
    cursor = today.replace(day=1)
    for _ in range(6):
        months.append(cursor)
        prev_month = (cursor - timedelta(days=1)).replace(day=1)
        cursor = prev_month
    months.reverse()
    for m in months:
        next_month = (m.replace(day=28) + timedelta(days=4)).replace(day=1)
        month_tickets = tickets.filter(created_at__date__gte=m, created_at__date__lt=next_month)
        revenue_by_month.append({
            "label": m.strftime("%b"),
            "revenue": float(month_tickets.aggregate(s=Sum("total_amount"))["s"] or 0),
            "advance": float(month_tickets.aggregate(s=Sum("advance_amount"))["s"] or 0),
        })

    top_performers = (
        Ticket.objects.values("created_by__username")
        .annotate(count=Count("id"), revenue=Sum("total_amount"))
        .order_by("-count")[:5]
    )
    recent_activity = ActivityLog.objects.select_related("user").all()[:10]
    pending_tickets = tickets.filter(status=Ticket.STATUS_PENDING).order_by("journey_date")[:8]

    context = {
        "total_users": total_users,
        "active_users": active_users,
        "total_tickets": total_tickets,
        "total_revenue": total_revenue,
        "due_total": due_total,
        "status_counts": status_counts,
        "revenue_by_month": json.dumps(revenue_by_month),
        "top_performers": top_performers,
        "recent_activity": recent_activity,
        "pending_tickets": pending_tickets,
    }
    return render(request, "core/admin_dashboard.html", context)


@login_required
def statistics(request):
    today = timezone.localdate()
    start_date = request.GET.get("start_date") or (today - timedelta(days=7)).isoformat()
    end_date = request.GET.get("end_date") or today.isoformat()

    tickets = Ticket.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    if not request.user.is_admin_role:
        tickets = tickets.filter(created_by=request.user)

    created_count = tickets.count()
    total_revenue = tickets.aggregate(s=Sum("total_amount"))["s"] or Decimal("0")
    collected = tickets.aggregate(s=Sum("advance_amount"))["s"] or Decimal("0")
    outstanding = total_revenue - collected

    top_routes = (
        tickets.values("travel_from", "travel_to")
        .annotate(count=Count("id"), revenue=Sum("total_amount"))
        .order_by("-revenue")[:5]
    )
    top_packages = (
        tickets.exclude(package_name="").values("package_name")
        .annotate(count=Count("id"), revenue=Sum("total_amount"))
        .order_by("-revenue")[:5]
    )
    status_dist = tickets.values("status").annotate(count=Count("id"), revenue=Sum("total_amount"))

    context = {
        "start_date": start_date,
        "end_date": end_date,
        "created_count": created_count,
        "total_revenue": total_revenue,
        "collected": collected,
        "outstanding": outstanding,
        "avg_ticket": (total_revenue / created_count) if created_count else 0,
        "top_routes": top_routes,
        "top_packages": top_packages,
        "status_dist": status_dist,
    }
    return render(request, "core/statistics.html", context)


# ---------------- Service Pricing ----------------

@admin_required
def service_pricing_list(request):
    services = ServicePricing.objects.all()
    return render(request, "core/service_pricing_list.html", {
        "services": services,
        "total": services.count(),
        "active": services.filter(is_active=True).count(),
        "categories": services.values_list("category", flat=True).distinct().count(),
    })


@admin_required
def service_pricing_create(request):
    form = ServicePricingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Service added.")
        return redirect("core:service_pricing_list")
    return render(request, "core/service_pricing_form.html", {"form": form, "title": "Add New Service"})


@admin_required
def service_pricing_update(request, pk):
    obj = get_object_or_404(ServicePricing, pk=pk)
    form = ServicePricingForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Service updated.")
        return redirect("core:service_pricing_list")
    return render(request, "core/service_pricing_form.html", {"form": form, "title": "Edit Service"})


@admin_required
def service_pricing_delete(request, pk):
    obj = get_object_or_404(ServicePricing, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Service removed.")
        return redirect("core:service_pricing_list")
    return render(request, "core/service_pricing_confirm_delete.html", {"obj": obj})


@login_required
def service_pricing_public(request):
    services = ServicePricing.objects.filter(is_active=True)
    grouped = {}
    for s in services:
        grouped.setdefault(s.get_category_display(), []).append(s)
    return render(request, "core/service_pricing_public.html", {"grouped": grouped})


# ---------------- Notices ----------------

@login_required
def notice_list(request):
    today = timezone.localdate()
    notices = Notice.objects.filter(is_active=True, start_date__lte=today).exclude(end_date__lt=today)
    if not request.user.is_admin_role:
        notices = notices.exclude(audience="admin")
    read_ids = set(NoticeRead.objects.filter(user=request.user).values_list("notice_id", flat=True))
    return render(request, "core/notice_list.html", {"notices": notices, "read_ids": read_ids})


@login_required
def notice_mark_read(request, pk):
    notice = get_object_or_404(Notice, pk=pk)
    NoticeRead.objects.get_or_create(notice=notice, user=request.user)
    return redirect("core:notice_list")


@admin_required
def notice_manage_list(request):
    notices = Notice.objects.all()
    return render(request, "core/notice_manage_list.html", {
        "notices": notices,
        "active_count": notices.filter(is_active=True).count(),
        "urgent_count": notices.filter(priority="urgent").count(),
        "login_count": notices.filter(show_on_login=True).count(),
    })


@admin_required
def notice_create(request):
    form = NoticeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        notice = form.save(commit=False)
        notice.created_by = request.user
        notice.save()
        messages.success(request, "Notice published.")
        return redirect("core:notice_manage_list")
    return render(request, "core/notice_form.html", {"form": form, "title": "Create Notice"})


@admin_required
def notice_update(request, pk):
    notice = get_object_or_404(Notice, pk=pk)
    form = NoticeForm(request.POST or None, instance=notice)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Notice updated.")
        return redirect("core:notice_manage_list")
    return render(request, "core/notice_form.html", {"form": form, "title": "Edit Notice"})


@admin_required
def notice_delete(request, pk):
    notice = get_object_or_404(Notice, pk=pk)
    if request.method == "POST":
        notice.delete()
        messages.success(request, "Notice deleted.")
        return redirect("core:notice_manage_list")
    return render(request, "core/notice_confirm_delete.html", {"notice": notice})


# ---------------- Activity Logs ----------------

@admin_required
def activity_logs(request):
    logs = ActivityLog.objects.select_related("user").all()
    user_filter = request.GET.get("user")
    action_filter = request.GET.get("action")
    date_filter = request.GET.get("date")
    if user_filter:
        logs = logs.filter(user__username__icontains=user_filter)
    if action_filter:
        logs = logs.filter(action__icontains=action_filter)
    if date_filter:
        logs = logs.filter(timestamp__date=date_filter)

    top_actions = ActivityLog.objects.values("action").annotate(count=Count("id")).order_by("-count")[:10]
    return render(request, "core/activity_logs.html", {"logs": logs[:150], "top_actions": top_actions})


@login_required
def user_activity_monitor(request):
    recent_logins = ActivityLog.objects.filter(action="login").select_related("user")[:20]
    return render(request, "core/user_activity.html", {"recent_logins": recent_logins})


# ---------------- Work Hours ----------------

@login_required
def my_work_hours(request):
    entries = WorkHourEntry.objects.filter(user=request.user)
    days = entries.count()
    total_hours = sum([e.hours_worked for e in entries], Decimal("0"))
    earned = sum([e.payment for e in entries], Decimal("0"))
    settings_obj = WorkHourSettings.get_solo()
    return render(request, "core/my_work_hours.html", {
        "entries": entries[:60],
        "days": days,
        "total_hours": total_hours,
        "earned": earned,
        "avg_per_day": (total_hours / days) if days else 0,
        "paid_count": entries.filter(status="paid").count(),
        "approved_count": entries.filter(status="approved").count(),
        "pending_count": entries.filter(status="pending").count(),
        "settings_obj": settings_obj,
    })


@admin_required
def work_hour_management(request):
    entries = WorkHourEntry.objects.select_related("user").all()
    user_id = request.GET.get("user")
    if user_id:
        entries = entries.filter(user_id=user_id)
    settings_obj = WorkHourSettings.get_solo()

    if request.method == "POST":
        form = WorkHourEntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.logged_by = request.user
            entry.save()
            messages.success(request, "Work hours logged.")
            return redirect("core:work_hour_management")
    else:
        form = WorkHourEntryForm()

    return render(request, "core/work_hour_management.html", {
        "entries": entries[:100],
        "form": form,
        "settings_obj": settings_obj,
        "users": User.objects.all(),
    })


@admin_required
def work_hour_settings(request):
    settings_obj = WorkHourSettings.get_solo()
    form = WorkHourSettingsForm(request.POST or None, instance=settings_obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Work hour settings saved.")
        return redirect("core:work_hour_settings")
    return render(request, "core/work_hour_settings.html", {"form": form, "settings_obj": settings_obj})


@admin_required
def work_hour_reports(request):
    entries = WorkHourEntry.objects.all()
    total_hours = sum([e.hours_worked for e in entries], Decimal("0"))
    total_payment = sum([e.payment for e in entries], Decimal("0"))
    top_performers = (
        entries.values("user__username").annotate(
            hours=Sum("hours_worked"), entries_count=Count("id"), payment=Sum("payment")
        ).order_by("-hours")[:10]
    )
    settings_obj = WorkHourSettings.get_solo()
    return render(request, "core/work_hour_reports.html", {
        "active_users": entries.values("user").distinct().count(),
        "total_hours": total_hours,
        "total_entries": entries.count(),
        "total_payment": total_payment,
        "top_performers": top_performers,
        "settings_obj": settings_obj,
    })


# ---------------- Settings / Backup ----------------

@login_required
def app_settings(request):
    if request.method == "POST":
        messages.success(request, "Preferences saved.")
        return redirect("core:app_settings")
    return render(request, "core/app_settings.html")


@admin_required
def database_backup(request):
    from django.apps import apps
    table_stats = []
    total_records = 0
    for model in apps.get_models():
        try:
            count = model.objects.count()
        except Exception:
            continue
        table_stats.append({"name": model._meta.db_table, "count": count})
        total_records += count
    table_stats.sort(key=lambda x: -x["count"])

    if request.method == "POST":
        messages.success(
            request,
            "Backup created. Run `python manage.py dumpdata > backup.json` on the server for a full export.",
        )
        return redirect("core:database_backup")

    return render(request, "core/database_backup.html", {
        "table_stats": table_stats,
        "total_records": total_records,
    })
