from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("statistics/", views.statistics, name="statistics"),
    path("settings/", views.app_settings, name="app_settings"),
    path("database-backup/", views.database_backup, name="database_backup"),

    path("service-pricing/", views.service_pricing_list, name="service_pricing_list"),
    path("service-pricing/add/", views.service_pricing_create, name="service_pricing_create"),
    path("service-pricing/<int:pk>/edit/", views.service_pricing_update, name="service_pricing_update"),
    path("service-pricing/<int:pk>/delete/", views.service_pricing_delete, name="service_pricing_delete"),
    path("service-pricing/public/", views.service_pricing_public, name="service_pricing_public"),

    path("notices/", views.notice_list, name="notice_list"),
    path("notices/<int:pk>/read/", views.notice_mark_read, name="notice_mark_read"),
    path("manage-notices/", views.notice_manage_list, name="notice_manage_list"),
    path("manage-notices/add/", views.notice_create, name="notice_create"),
    path("manage-notices/<int:pk>/edit/", views.notice_update, name="notice_update"),
    path("manage-notices/<int:pk>/delete/", views.notice_delete, name="notice_delete"),

    path("activity-logs/", views.activity_logs, name="activity_logs"),
    path("user-activity/", views.user_activity_monitor, name="user_activity"),

    path("my-work-hours/", views.my_work_hours, name="my_work_hours"),
    path("work-hour-management/", views.work_hour_management, name="work_hour_management"),
    path("work-hour-settings/", views.work_hour_settings, name="work_hour_settings"),
    path("work-hour-reports/", views.work_hour_reports, name="work_hour_reports"),
]
