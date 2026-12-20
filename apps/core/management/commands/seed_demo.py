from django.core.management.base import BaseCommand
from faker import Faker
from apps.accounts.models import User
from apps.listings.models import ServiceListing

class Command(BaseCommand):
    help = "Seed demo users and service listings for ServiceHub"

    def handle(self, *args, **options):
        fake = Faker()
        provider, _ = User.objects.get_or_create(
            email="provider@servicehub.local",
            defaults={"username": "rahul_pro", "is_verified": True},
        )
        provider.set_password("demo1234")
        provider.save()

        customer, _ = User.objects.get_or_create(
            email="customer@servicehub.local",
            defaults={"username": "ananya_user", "is_verified": True},
        )
        customer.set_password("demo1234")
        customer.save()

        samples = [
            ("Split AC Deep Cleaning & Gas Check", "ac_repair", 799, 550, "South Delhi", 28.5355, 77.2410),
            ("Emergency Pipe Leak & Tap Repair", "plumbing", 450, 300, "Connaught Place", 28.6315, 77.2167),
            ("Home Wiring & MCB Panel Inspection", "electrician", 600, 400, "Karol Bagh", 28.6517, 77.1907),
            ("Python & DSA 1-on-1 Interview Tutoring", "tutoring", 1000, 700, "Hauz Khas", 28.5494, 77.2001),
            ("Full 2BHK Deep Home Cleaning", "cleaning", 2200, 1700, "Noida Sector 18", 28.5708, 77.3261),
            ("Custom Wardrobe Door & Hinge Repair", "carpentry", 550, 350, "Dwarka", 28.5921, 77.0460),
        ]
        for title, cat, ask, mn, area, lat, lon in samples:
            ServiceListing.objects.get_or_create(
                provider=provider,
                title=title,
                defaults={
                    "description": fake.paragraph(nb_sentences=3),
                    "category": cat,
                    "asking_price": ask,
                    "min_price": mn,
                    "area_label": area,
                    "latitude": lat,
                    "longitude": lon,
                    "service_radius_km": 12,
                },
            )
        self.stdout.write(self.style.SUCCESS("Seeded ServiceHub demo data!"))
        self.stdout.write("Provider login: provider@servicehub.local / demo1234")
        self.stdout.write("Customer login: customer@servicehub.local / demo1234")
