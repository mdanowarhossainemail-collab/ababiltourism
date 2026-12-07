import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.models import ActivityLog
from .forms import TicketForm, TicketSearchForm
from .models import Ticket
from .pdf_utils import render_to_pdf


@login_required
def ticket_list(request):
    tickets = Ticket.objects.select_related("created_by").all()
    form = TicketSearchForm(request.GET or None)

    if form.is_valid():
        data = form.cleaned_data
        if data.get("ticket_id"):
            tickets = tickets.filter(ticket_id__icontains=data["ticket_id"])
        if data.get("customer_name"):
            tickets = tickets.filter(full_name__icontains=data["customer_name"])
        if data.get("mobile_number"):
            tickets = tickets.filter(mobile_number__icontains=data["mobile_number"])
        if data.get("status"):
            tickets = tickets.filter(status=data["status"])
        if data.get("from_date"):
            tickets = tickets.filter(journey_date__gte=data["from_date"])
        if data.get("to_date"):
            tickets = tickets.filter(journey_date__lte=data["to_date"])

    total_count = tickets.count()
    return render(request, "tickets/ticket_list.html", {
        "tickets": tickets[:200],
        "form": form,
        "total_count": total_count,
    })


@login_required
def ticket_create(request):
    form = TicketForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ticket = form.save(commit=False)
        ticket.created_by = request.user
        ticket.save()
        ActivityLog.log(request.user, "ticket_created", f"Created ticket {ticket.ticket_id}", getattr(request, "client_ip", None))
        messages.success(request, f"Ticket {ticket.ticket_id} created successfully.")
        return redirect("tickets:detail", pk=ticket.pk)
    return render(request, "tickets/ticket_form.html", {"form": form, "title": "Create New Ticket"})


@login_required
def ticket_update(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    form = TicketForm(request.POST or None, instance=ticket)
    if request.method == "POST" and form.is_valid():
        form.save()
        ActivityLog.log(request.user, "ticket_updated", f"Updated ticket {ticket.ticket_id}", getattr(request, "client_ip", None))
        messages.success(request, f"Ticket {ticket.ticket_id} updated successfully.")
        return redirect("tickets:detail", pk=ticket.pk)
    return render(request, "tickets/ticket_form.html", {"form": form, "title": f"Edit {ticket.ticket_id}", "ticket": ticket})


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    ActivityLog.log(request.user, "ticket_previewed", f"Viewed ticket {ticket.ticket_id}", getattr(request, "client_ip", None))
    return render(request, "tickets/ticket_detail.html", {"ticket": ticket})


@login_required
def ticket_delete(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    if request.method == "POST":
        ticket_id = ticket.ticket_id
        ticket.delete()
        ActivityLog.log(request.user, "ticket_deleted", f"Deleted ticket {ticket_id}", getattr(request, "client_ip", None))
        messages.success(request, f"Ticket {ticket_id} deleted.")
        return redirect("tickets:list")
    return render(request, "tickets/ticket_confirm_delete.html", {"ticket": ticket})


@login_required
def ticket_pdf(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    ActivityLog.log(request.user, "pdf_generated", f"Printed ticket {ticket.ticket_id}", getattr(request, "client_ip", None))
    return render_to_pdf("tickets/pdf/ticket_pdf.html", {"ticket": ticket}, filename=f"{ticket.ticket_id}.pdf")


@login_required
def ticket_bulk_pdf(request):
    ids = request.GET.getlist("ids") or request.POST.getlist("ids")
    tickets = Ticket.objects.filter(pk__in=ids)
    if not tickets.exists():
        messages.error(request, "No tickets selected for bulk print.")
        return redirect("tickets:list")
    ActivityLog.log(request.user, "pdf_generated", f"Bulk printed {tickets.count()} tickets", getattr(request, "client_ip", None))
    return render_to_pdf("tickets/pdf/ticket_bulk_pdf.html", {"tickets": tickets}, filename="tickets_bulk.pdf")


@login_required
def manage_tickets(request):
    tickets = Ticket.objects.all()
    quick_filter = request.GET.get("quick")
    today = timezone.localdate()
    if quick_filter == "today":
        tickets = tickets.filter(journey_date=today)
    elif quick_filter == "tomorrow":
        tickets = tickets.filter(journey_date=today + timezone.timedelta(days=1))
    elif quick_filter == "created_today":
        tickets = tickets.filter(created_at__date=today)
    elif quick_filter == "last7":
        tickets = tickets.filter(created_at__date__gte=today - timezone.timedelta(days=7))
    elif quick_filter == "last30":
        tickets = tickets.filter(created_at__date__gte=today - timezone.timedelta(days=30))

    status = request.GET.get("status")
    route = request.GET.get("route")
    if status:
        tickets = tickets.filter(status=status)
    if route:
        tickets = tickets.filter(Q(travel_from__icontains=route) | Q(travel_to__icontains=route))

    routes = Ticket.objects.values_list("travel_from", "travel_to").distinct()
    total = tickets.count()
    return render(request, "tickets/manage_tickets.html", {
        "tickets": tickets[:100],
        "total": total,
        "routes": routes,
    })


@login_required
def search_tickets(request):
    query = request.GET.get("q", "").strip()
    field = request.GET.get("field", "all")
    results = None
    if query:
        if field == "customer":
            results = Ticket.objects.filter(full_name__icontains=query)
        elif field == "mobile":
            results = Ticket.objects.filter(mobile_number__icontains=query)
        elif field == "ticket_id":
            results = Ticket.objects.filter(ticket_id__icontains=query)
        elif field == "route":
            results = Ticket.objects.filter(Q(travel_from__icontains=query) | Q(travel_to__icontains=query))
        else:
            results = Ticket.objects.filter(
                Q(full_name__icontains=query) | Q(mobile_number__icontains=query)
                | Q(ticket_id__icontains=query) | Q(travel_from__icontains=query)
                | Q(travel_to__icontains=query) | Q(package_name__icontains=query)
            )
    return render(request, "tickets/search_tickets.html", {"query": query, "field": field, "results": results})


@login_required
def return_journey_export(request):
    tickets = Ticket.objects.exclude(status=Ticket.STATUS_CANCELLED).order_by("return_date")
    return_from = request.GET.get("return_from")
    package = request.GET.get("package")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    if return_from:
        tickets = tickets.filter(return_from=return_from)
    if package:
        tickets = tickets.filter(package_name=package)
    if date_from:
        tickets = tickets.filter(return_date__gte=date_from)
    if date_to:
        tickets = tickets.filter(return_date__lte=date_to)

    today = timezone.localdate()
    total_returns = tickets.count()
    today_returns = tickets.filter(return_date=today).count()
    tomorrow_returns = tickets.filter(return_date=today + timezone.timedelta(days=1)).count()
    next7_returns = tickets.filter(return_date__gte=today, return_date__lte=today + timezone.timedelta(days=7)).count()

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="return_journey.csv"'
        writer = csv.writer(response)
        writer.writerow(["Customer Name", "Mobile", "Return From", "Return Date", "Travelers", "Package", "Created By"])
        for t in tickets:
            writer.writerow([t.full_name, t.mobile_number, t.return_from, t.return_date, t.total_travelers, t.package_name, t.created_by])
        return response

    if request.GET.get("export") == "pdf":
        return render_to_pdf("tickets/pdf/return_journey_pdf.html", {"tickets": tickets}, filename="return_journey.pdf")

    return render(request, "tickets/return_journey.html", {
        "tickets": tickets[:100],
        "total_returns": total_returns,
        "today_returns": today_returns,
        "tomorrow_returns": tomorrow_returns,
        "next7_returns": next7_returns,
    })


@login_required
def print_queue(request):
    tickets = Ticket.objects.all()
    filter_type = request.GET.get("filter")
    if filter_type == "ready":
        tickets = tickets.filter(status=Ticket.STATUS_PAID)
    elif filter_type == "urgent":
        tickets = tickets.filter(journey_date__lte=timezone.localdate() + timezone.timedelta(days=3))

    total = Ticket.objects.count()
    paid = Ticket.objects.filter(status=Ticket.STATUS_PAID).count()
    pending = Ticket.objects.filter(status=Ticket.STATUS_PENDING).count()
    return render(request, "tickets/print_queue.html", {
        "tickets": tickets[:100],
        "total": total,
        "paid": paid,
        "pending": pending,
    })
