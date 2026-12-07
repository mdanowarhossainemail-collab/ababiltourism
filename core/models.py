from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class ServicePricing(models.Model):
    CATEGORY_CHOICES = [
        ("transportation", "Transportation"),
        ("accommodation", "Accommodation"),
        ("package", "Package"),
        ("other", "Other Services"),
    ]
    UNIT_CHOICES = [
        ("per_person", "per Person"),
        ("per_day", "per day"),
        ("per_trip", "per trip"),
        ("flat", "flat"),
    ]

    name = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="other")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    currency = models.CharField(max_length=5, default="SAR")
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default="flat")
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "order", "name"]
        verbose_name_plural = "Service Pricing"

    def __str__(self):
        return f"{self.name} ({self.price} {self.currency})"


class Notice(models.Model):
    TYPE_CHOICES = [
        ("announcement", "Announcement"),
        ("update", "Update"),
        ("alert", "Alert"),
    ]
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("normal", "Normal"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]
    AUDIENCE_CHOICES = [
        ("all", "All"),
        ("admin", "Admins Only"),
        ("user", "Users Only"),
    ]

    title = models.CharField(max_length=200)
    content = models.TextField()
    notice_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="announcement")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="normal")
    audience = models.CharField(max_length=10, choices=AUDIENCE_CHOICES, default="all")
    show_on_login = models.BooleanField(default=True)
    show_on_dashboard = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_current(self):
        today = timezone.localdate()
        if not self.is_active:
            return False
        if self.start_date and today < self.start_date:
            return False
        if self.end_date and today > self.end_date:
            return False
        return True


class NoticeRead(models.Model):
    notice = models.ForeignKey(Notice, on_delete=models.CASCADE, related_name="reads")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("notice", "user")


class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="activity_logs")
    action = models.CharField(max_length=60)
    details = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.user}: {self.action} @ {self.timestamp:%Y-%m-%d %H:%M}"

    @staticmethod
    def log(user, action, details="", ip_address=None):
        ActivityLog.objects.create(user=user, action=action, details=details, ip_address=ip_address)


class WorkHourSettings(models.Model):
    currency_code = models.CharField(max_length=10, default="BDT")
    minimum_daily_hours = models.PositiveIntegerField(default=5)
    full_day_payment = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("500.00"))
    hourly_rate_below_minimum = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("100.00"))
    monthly_full_payment = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("15000.00"))
    auto_calculate_payment = models.BooleanField(default=True)
    enable_overtime = models.BooleanField(default=False)
    overtime_threshold_hours = models.PositiveIntegerField(default=8)
    overtime_multiplier = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal("1.5"))

    class Meta:
        verbose_name_plural = "Work Hour Settings"

    def __str__(self):
        return "Work Hour Settings"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class WorkHourEntry(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("paid", "Paid"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="work_hours")
    date = models.DateField(default=timezone.localdate)
    start_time = models.TimeField(blank=True, null=True)
    end_time = models.TimeField(blank=True, null=True)
    break_minutes = models.PositiveIntegerField(default=0)
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    payment = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    logged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="work_hours_logged"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.user} - {self.date} ({self.hours_worked}h)"

    def calculate_payment(self, settings_obj=None):
        settings_obj = settings_obj or WorkHourSettings.get_solo()
        if not settings_obj.auto_calculate_payment:
            return self.payment
        if self.hours_worked >= settings_obj.minimum_daily_hours:
            pay = settings_obj.full_day_payment
        else:
            pay = self.hours_worked * settings_obj.hourly_rate_below_minimum
        if settings_obj.enable_overtime and self.hours_worked > settings_obj.overtime_threshold_hours:
            extra_hours = self.hours_worked - settings_obj.overtime_threshold_hours
            pay += extra_hours * settings_obj.hourly_rate_below_minimum * settings_obj.overtime_multiplier
        return pay

    def save(self, *args, **kwargs):
        settings_obj = WorkHourSettings.get_solo()
        if settings_obj.auto_calculate_payment:
            self.payment = self.calculate_payment(settings_obj)
        super().save(*args, **kwargs)
