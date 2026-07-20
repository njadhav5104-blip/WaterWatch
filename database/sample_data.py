"""
database/sample_data.py

Standalone raw sample-data generator for the `waterwatch` MongoDB database.
This mirrors what `backend/api/management/commands/seed_data.py` inserts via
Django, but can also be run directly with `python sample_data.py` against a
local MongoDB instance if you want to seed data WITHOUT going through Django.

Usage:
    pip install pymongo
    python sample_data.py
"""

import random
import uuid
from datetime import datetime, timedelta

from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/waterwatch"

ACTIVITIES = {
    "Bathing": (40, 80),
    "Drinking": (2, 5),
    "Washing": (20, 50),
    "Cooking": (10, 25),
    "Gardening": (15, 60),
    "Cleaning": (10, 30),
}


def build_sample_users():
    return [
        {
            "user_id": str(uuid.uuid4()),
            "username": "demo_user",
            "email": "demo_user@example.com",
            "password": "Demo@1234",  # NOTE: plaintext here only for the raw sample;
                                       # Django seed command hashes it properly.
            "date_joined": datetime.utcnow() - timedelta(days=45),
        },
        {
            "user_id": str(uuid.uuid4()),
            "username": "eco_warrior",
            "email": "eco_warrior@example.com",
            "password": "Eco@5678",
            "date_joined": datetime.utcnow() - timedelta(days=20),
        },
    ]


def build_sample_logs(user_id, days=30):
    logs = []
    today = datetime.utcnow().date()
    for day_offset in range(days):
        log_date = today - timedelta(days=day_offset)
        # 3-5 activities logged per day
        for activity in random.sample(list(ACTIVITIES.keys()), k=random.randint(3, 5)):
            low, high = ACTIVITIES[activity]
            logs.append({
                "user_id": user_id,
                "activity": activity,
                "litres_used": round(random.uniform(low, high), 1),
                "date": log_date.isoformat(),
                "created_at": datetime.utcnow(),
            })
    return logs


def main():
    client = MongoClient(MONGO_URI)
    db = client.get_database()

    users = build_sample_users()
    db.users.delete_many({})
    db.users.insert_many(users)

    db.daily_water_logs.delete_many({})
    all_logs = []
    for user in users:
        all_logs.extend(build_sample_logs(user["user_id"]))
    db.daily_water_logs.insert_many(all_logs)

    print(f"Inserted {len(users)} users and {len(all_logs)} water log entries.")


if __name__ == "__main__":
    main()
