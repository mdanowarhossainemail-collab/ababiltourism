from django.contrib import admin
from .models import Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_id", "full_name", "mobile_number", "journey_date", "route_display", "total_amount", "status")
    list_filter = ("status", "hotel_type", "payment_method")
    search_fields = ("ticket_id", "full_name", "mobile_number")
    readonly_fields = ("ticket_id", "created_at", "updated_at")
