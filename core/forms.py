from django import forms

from .models import Notice, ServicePricing, WorkHourEntry, WorkHourSettings


class ServicePricingForm(forms.ModelForm):
    class Meta:
        model = ServicePricing
        fields = ["name", "description", "category", "price", "currency", "unit", "is_active", "order"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            else:
                field.widget.attrs.setdefault("class", "form-control")


class NoticeForm(forms.ModelForm):
    class Meta:
        model = Notice
        fields = [
            "title", "content", "notice_type", "priority", "audience",
            "show_on_login", "show_on_dashboard", "is_active", "start_date", "end_date",
        ]
        widgets = {
            "content": forms.Textarea(attrs={"rows": 6}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            else:
                field.widget.attrs.setdefault("class", "form-control")


class WorkHourSettingsForm(forms.ModelForm):
    class Meta:
        model = WorkHourSettings
        fields = [
            "currency_code", "minimum_daily_hours", "full_day_payment",
            "hourly_rate_below_minimum", "monthly_full_payment",
            "auto_calculate_payment", "enable_overtime",
            "overtime_threshold_hours", "overtime_multiplier",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            else:
                field.widget.attrs.setdefault("class", "form-control")


class WorkHourEntryForm(forms.ModelForm):
    class Meta:
        model = WorkHourEntry
        fields = ["user", "date", "start_time", "end_time", "break_minutes", "hours_worked", "status"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
