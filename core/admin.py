from django.contrib import admin
from .models import ActivityLog, Notice, ServicePricing, WorkHourEntry, WorkHourSettings


@admin.register(ServicePricing)
class ServicePricingAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "currency", "unit", "is_active")
    list_filter = ("category", "is_active")


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ("title", "notice_type", "priority", "audience", "is_active", "start_date", "end_date")
    list_filter = ("notice_type", "priority", "is_active")


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("user", "action", "timestamp", "ip_address")
    list_filter = ("action",)
    search_fields = ("user__username", "action", "details")


@admin.register(WorkHourSettings)
class WorkHourSettingsAdmin(admin.ModelAdmin):
    list_display = ("currency_code", "minimum_daily_hours", "full_day_payment", "monthly_full_payment")


@admin.register(WorkHourEntry)
class WorkHourEntryAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "hours_worked", "payment", "status")
    list_filter = ("status",)
