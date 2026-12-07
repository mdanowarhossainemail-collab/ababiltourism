from django.urls import path

from . import views

app_name = "tickets"

urlpatterns = [
    path("", views.ticket_list, name="list"),
    path("create/", views.ticket_create, name="create"),
    path("manage/", views.manage_tickets, name="manage"),
    path("search/", views.search_tickets, name="search"),
    path("print-queue/", views.print_queue, name="print_queue"),
    path("return-journey/", views.return_journey_export, name="return_journey"),
    path("bulk-pdf/", views.ticket_bulk_pdf, name="bulk_pdf"),
    path("<int:pk>/", views.ticket_detail, name="detail"),
    path("<int:pk>/edit/", views.ticket_update, name="update"),
    path("<int:pk>/delete/", views.ticket_delete, name="delete"),
    path("<int:pk>/pdf/", views.ticket_pdf, name="pdf"),
]
