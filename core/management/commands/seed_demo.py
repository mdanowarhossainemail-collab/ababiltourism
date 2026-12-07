from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from accounts.models import User
from core.models import ServicePricing, WorkHourSettings
from tickets.models import Ticket


class Command(BaseCommand):
    help = "Seed the database with demo service pricing and sample tickets for ababiltourism."

    def handle(self, *args, **options):
        WorkHourSettings.get_solo()

        services = [
            ("Business Class Bus Seat", "transportation", 250, "per_person"),
            ("Standard Class Bus Seat", "transportation", 100, "per_person"),
            ("Millennium Makkah Al Naseem 5 Star", "accommodation", 300, "per_day"),
            ("Palestine Hotel Makkah 5 Star", "accommodation", 380, "per_day"),
            ("Rizq Palace 4 Star", "accommodation", 150, "per_day"),
        ]
        for name, cat, price, unit in services:
            ServicePricing.objects.get_or_create(
                name=name, defaults={"category": cat, "price": Decimal(price), "unit": unit, "is_active": True}
            )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(services)} service pricing entries."))

        admin_user = User.objects.filter(is_superuser=True).first()
        if admin_user and not Ticket.objects.exists():
            demo_tickets = [
                ("Mohammad Rahim", "Bangladeshi", "+8801711000000", "Makkah", "Madinah", 3, 480, 100),
                ("Abdul Karim", "Pakistani", "+923001234567", "Makkah", "", 5, 800, 200),
                ("Ayesha Siddiqua", "Indian", "0501234567", "Makkah", "Madinah", 2, 190, 190),
            ]
            for name, nat, mobile, tf, tt, days, total, advance in demo_tickets:
                Ticket.objects.create(
                    full_name=name, nationality=nat, mobile_number=mobile,
                    travel_from=tf, travel_to=tt, journey_date=date.today() + timedelta(days=10),
                    number_of_days=days, total_travelers=1,
                    total_amount=Decimal(total), advance_amount=Decimal(advance),
                    status=Ticket.STATUS_PAID if advance == total else Ticket.STATUS_PENDING,
                    created_by=admin_user,
                )
            self.stdout.write(self.style.SUCCESS(f"Seeded {len(demo_tickets)} demo tickets."))
        else:
            self.stdout.write("Tickets already exist or no admin user found — skipping ticket seed.")
