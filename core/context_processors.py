from django.conf import settings
from django.utils import timezone

from .models import Notice


def agency_context(request):
    ctx = {
        "AGENCY_NAME": getattr(settings, "AGENCY_NAME", "Ababil Tourism Hajj and Umrah Travel Agency"),
        "AGENCY_SHORT_NAME": getattr(settings, "AGENCY_SHORT_NAME", "Ababil Tourism"),
    }
    if request.user.is_authenticated:
        today = timezone.localdate()
        notices = Notice.objects.filter(is_active=True, show_on_dashboard=True, start_date__lte=today).exclude(
            end_date__lt=today
        )
        if not request.user.is_admin_role:
            notices = notices.exclude(audience="admin")
        ctx["dashboard_notices"] = notices.order_by("-created_at")[:5]
        ctx["unread_notice_count"] = notices.exclude(reads__user=request.user).count()
    return ctx
