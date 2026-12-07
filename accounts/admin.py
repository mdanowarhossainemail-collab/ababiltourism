from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


class AgencyUserAdmin(UserAdmin):
    list_display = ("username", "email", "role", "phone", "is_active", "last_login")
    fieldsets = UserAdmin.fieldsets + (
        ("Agency Info", {"fields": ("role", "phone", "is_active_agent")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Agency Info", {"fields": ("role", "phone")}),
    )


admin.site.register(User, AgencyUserAdmin)
