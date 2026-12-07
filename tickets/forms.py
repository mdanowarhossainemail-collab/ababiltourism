from django import forms

from .models import Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = [
            "full_name", "nationality", "mobile_number", "whatsapp_number",
            "document_type", "document_number",
            "travel_from", "travel_to", "return_from", "package_name",
            "journey_date", "journey_time", "number_of_days", "return_date",
            "total_travelers", "hotel_type", "pickup_point",
            "makkah_stay_details", "madinah_stay_details",
            "total_amount", "advance_amount", "payment_method", "payment_receipt_no",
            "office_name", "status", "remarks",
        ]
        widgets = {
            "journey_date": forms.DateInput(attrs={"type": "date"}),
            "return_date": forms.DateInput(attrs={"type": "date"}),
            "journey_time": forms.TimeInput(attrs={"type": "time"}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            existing = field.widget.attrs.get("class", "")
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = (existing + " form-check-input").strip()
            else:
                field.widget.attrs["class"] = (existing + " form-control").strip()
        self.fields["full_name"].widget.attrs["placeholder"] = "Enter customer's full name"
        self.fields["mobile_number"].widget.attrs["placeholder"] = "+966 5X XXX XXXX"


class TicketSearchForm(forms.Form):
    ticket_id = forms.CharField(required=False)
    customer_name = forms.CharField(required=False)
    mobile_number = forms.CharField(required=False)
    status = forms.ChoiceField(required=False, choices=[("", "All Status")] + Ticket.STATUS_CHOICES)
    from_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    to_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
