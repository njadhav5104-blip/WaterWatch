"""
api/models.py

MongoDB collections, modeled with MongoEngine documents.

Collections:
    - users              -> WaterUser
    - daily_water_logs   -> DailyWaterLog
"""

import uuid
from datetime import datetime

import mongoengine as me
from django.contrib.auth.hashers import check_password, make_password

# Activities allowed for a water usage entry, with typical litres used
# (used as a reference/default and for validation choices).
ACTIVITY_CHOICES = (
    "Bathing",
    "Drinking",
    "Washing",
    "Cooking",
    "Gardening",
    "Cleaning",
    "Other",
)


class WaterUser(me.Document):
    """MongoDB `users` collection."""

    meta = {"collection": "users"}

    user_id = me.StringField(default=lambda: str(uuid.uuid4()), unique=True)
    username = me.StringField(required=True, unique=True, max_length=150)
    email = me.EmailField(required=True, unique=True)
    password = me.StringField(required=True)  # stored as a Django password hash
    date_joined = me.DateTimeField(default=datetime.utcnow)

    def set_password(self, raw_password: str) -> None:
        self.password = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password)

    def to_public_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "date_joined": self.date_joined.isoformat(),
        }


class DailyWaterLog(me.Document):
    """MongoDB `daily_water_logs` collection."""

    meta = {
        "collection": "daily_water_logs",
        "indexes": ["user_id", "date", ("user_id", "date")],
    }

    user_id = me.StringField(required=True)
    activity = me.StringField(required=True, choices=ACTIVITY_CHOICES)
    litres_used = me.FloatField(required=True, min_value=0.01)
    date = me.StringField(required=True)  # stored as "YYYY-MM-DD" for easy range queries
    created_at = me.DateTimeField(default=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "activity": self.activity,
            "litres_used": self.litres_used,
            "date": self.date,
            "created_at": self.created_at.isoformat(),
        }
