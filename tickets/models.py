from decimal import Decimal
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Ticket(models.Model):
    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PAID, "Paid"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    HOTEL_CHOICES = [
        ("", "Select Hotel Type"),
        ("economy", "Economy"),
        ("standard", "Standard"),
        ("deluxe", "Deluxe"),
        ("5star", "5 Star"),
    ]

    DOCUMENT_CHOICES = [
        ("", "Select Document Type"),
        ("passport", "Passport"),
        ("iqama", "Iqama"),
        ("national_id", "National ID"),
    ]

    PAYMENT_METHOD_CHOICES = [
        ("cash", "Cash"),
        ("bank", "Bank Transfer"),
        ("card", "Card"),
        ("mobile_banking", "Mobile Banking"),
    ]

    # Ticket identity
    ticket_id = models.CharField(max_length=40, unique=True, editable=False)

    # Customer information
    full_name = models.CharField(max_length=150)
    nationality = models.CharField(max_length=80, blank=True)
    mobile_number = models.CharField(max_length=30)
    whatsapp_number = models.CharField(max_length=30, blank=True)
    document_type = models.CharField(max_length=20, choices=DOCUMENT_CHOICES, blank=True)
    document_number = models.CharField(max_length=60, blank=True)

    # Travel details
    travel_from = models.CharField(max_length=80, default="Makkah")
    travel_to = models.CharField(max_length=80, blank=True)
    return_from = models.CharField(max_length=80, blank=True)
    package_name = models.CharField(max_length=150, blank=True)
    journey_date = models.DateField()
    journey_time = models.TimeField(default="08:00")
    number_of_days = models.PositiveIntegerField(default=1)
    return_date = models.DateField(blank=True, null=True)
    total_travelers = models.PositiveIntegerField(default=1)
    hotel_type = models.CharField(max_length=20, choices=HOTEL_CHOICES, blank=True)
    pickup_point = models.CharField(max_length=150, blank=True)
    makkah_stay_details = models.CharField(max_length=200, blank=True)
    madinah_stay_details = models.CharField(max_length=200, blank=True)

    # Payment
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    advance_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="cash")
    payment_receipt_no = models.CharField(max_length=80, blank=True)

    # Additional
    office_name = models.CharField(max_length=150, default="Ababil Tourism Hajj and Umrah Travel Agency")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_PENDING)
    remarks = models.TextField(blank=True)

    # Meta
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="tickets_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ticket_id} - {self.full_name}"

    @property
    def due_amount(self):
        return (self.total_amount or Decimal("0.00")) - (self.advance_amount or Decimal("0.00"))

    @property
    def route_display(self):
        if self.travel_to:
            return f"{self.travel_from} → {self.travel_to}"
        return self.travel_from

    @property
    def is_past_journey(self):
        return self.journey_date and self.journey_date < timezone.localdate()

    def get_absolute_url(self):
        return reverse("tickets:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            self.ticket_id = self._generate_ticket_id()
        super().save(*args, **kwargs)

    def _generate_ticket_id(self):
        today_str = timezone.localdate().strftime("%Y%m%d")
        prefix = f"ABABIL-{today_str}-"
        last = (
            Ticket.objects.filter(ticket_id__startswith=prefix)
            .order_by("-ticket_id")
            .first()
        )
        if last:
            try:
                last_seq = int(last.ticket_id.split("-")[-1])
            except (ValueError, IndexError):
                last_seq = 0
        else:
            last_seq = 0
        return f"{prefix}{last_seq + 1:04d}"
