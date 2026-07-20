"""
Management command: seed the database with sample users and 30 days of
water usage logs.

Usage:
    python manage.py seed_data
"""

import random
from datetime import datetime, timedelta

from django.contrib.auth.models import User as DjangoUser
from django.core.management.base import BaseCommand
from rest_framework.authtoken.models import Token

from api.logic import ACTIVITY_RATES
from api.models import DailyWaterLog, WaterUser

SAMPLE_USERS = [
    {"username": "demo_user", "email": "demo_user@example.com", "password": "Demo@1234"},
    {"username": "eco_warrior", "email": "eco_warrior@example.com", "password": "Eco@5678"},
]


class Command(BaseCommand):
    help = "Seed WaterWatch with sample users and 30 days of water usage logs."

    def handle(self, *args, **options):
        DailyWaterLog.objects.delete()
        WaterUser.objects.delete()

        for entry in SAMPLE_USERS:
            django_user, created = DjangoUser.objects.get_or_create(
                username=entry["username"], defaults={"email": entry["email"]}
            )
            django_user.set_password(entry["password"])
            django_user.email = entry["email"]
            django_user.save()
            Token.objects.get_or_create(user=django_user)

            mongo_user = WaterUser(username=entry["username"], email=entry["email"])
            mongo_user.set_password(entry["password"])
            mongo_user.save()

            self._seed_logs_for(mongo_user.user_id)

            self.stdout.write(self.style.SUCCESS(f"Seeded user '{entry['username']}'"))

        self.stdout.write(self.style.SUCCESS("Done. Sample login: demo_user / Demo@1234"))

    def _seed_logs_for(self, user_id: str, days: int = 30):
        today = datetime.utcnow().date()
        activities = list(ACTIVITY_RATES.keys())

        for offset in range(days):
            day = today - timedelta(days=offset)
            for activity in random.sample(activities, k=random.randint(3, 5)):
                base = ACTIVITY_RATES[activity]
                litres = round(base * random.uniform(0.6, 1.4), 1)
                DailyWaterLog(
                    user_id=user_id,
                    activity=activity,
                    litres_used=litres,
                    date=day.isoformat(),
                ).save()
