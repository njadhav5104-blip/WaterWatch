"""
api/logic.py

Core domain logic for WaterWatch, implemented with OOP as required:

    - UsageLog:            add / update / delete / view daily & monthly usage
    - ConservationAdvisor:  averages, comparison to limits, tips, score

Demonstrates:
    - lists                 (UsageLog.entries)
    - dictionaries           (ACTIVITY_RATES, per-activity totals)
    - list comprehensions    (monthly totals, filtering by date)
    - math module             (average / rounding)
    - datetime module         (month-wise grouping)
    - regex + exception handling (via api.utils)
"""

import math
from collections import defaultdict
from datetime import datetime

from pymongo import DESCENDING

from api.models import DailyWaterLog
from api.utils import InvalidUsageError, validate_activity, validate_date, validate_litres

# Reference litres for common activities (used for defaults / display context).
ACTIVITY_RATES = {
    "Bathing": 65,
    "Drinking": 3,
    "Washing": 35,
    "Cooking": 15,
    "Gardening": 30,
    "Cleaning": 20,
    "Other": 10,
}

# WHO/typical household recommended daily total (litres per person).
RECOMMENDED_DAILY_LIMIT = 135


class UsageLog:
    """
    Manages a single user's water-usage entries.

    Backed by MongoDB (DailyWaterLog) but also keeps an in-memory `entries`
    list (list of dicts) mirroring the required "use lists to store daily
    water usage" concept, which is handy for reports without extra queries.
    """

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.entries: list[dict] = []  # list of {"activity":..., "litres_used":..., "date":...}
        self._load_from_db()

    # ---------- internal ----------

    def _load_from_db(self):
        docs = DailyWaterLog.objects(user_id=self.user_id).order_by("-date")
        self.entries = [d.to_dict() for d in docs]

    # ---------- CRUD ----------

    def add_usage(self, activity: str, litres_used, date: str = None) -> dict:
        """Validate and add a new usage entry. Raises InvalidUsageError/InvalidDateError."""
        litres = validate_litres(litres_used)
        activity = validate_activity(activity, ACTIVITY_RATES.keys())
        date = validate_date(date or datetime.utcnow().strftime("%Y-%m-%d"))

        doc = DailyWaterLog(
            user_id=self.user_id, activity=activity, litres_used=litres, date=date
        )
        doc.save()

        entry = doc.to_dict()
        self.entries.insert(0, entry)
        return entry

    def update_usage(self, log_id: str, activity: str = None, litres_used=None, date: str = None) -> dict:
        doc = DailyWaterLog.objects(id=log_id, user_id=self.user_id).first()
        if not doc:
            raise LookupError("Usage entry not found.")

        if activity is not None:
            doc.activity = validate_activity(activity, ACTIVITY_RATES.keys())
        if litres_used is not None:
            doc.litres_used = validate_litres(litres_used)
        if date is not None:
            doc.date = validate_date(date)

        doc.save()
        self._load_from_db()
        return doc.to_dict()

    def delete_usage(self, log_id: str) -> bool:
        doc = DailyWaterLog.objects(id=log_id, user_id=self.user_id).first()
        if not doc:
            raise LookupError("Usage entry not found.")
        doc.delete()
        self._load_from_db()
        return True

    # ---------- reports ----------

    def daily_report(self, date: str) -> dict:
        """View a single day's usage, broken down by activity."""
        date = validate_date(date)
        day_entries = [e for e in self.entries if e["date"] == date]

        by_activity = defaultdict(float)
        for e in day_entries:
            by_activity[e["activity"]] += e["litres_used"]

        total = sum(e["litres_used"] for e in day_entries)  # list comprehension-driven sum
        return {
            "date": date,
            "total_litres": round(total, 2),
            "by_activity": dict(by_activity),
            "entries": day_entries,
        }

    def monthly_report(self, year: int, month: int) -> dict:
        """
        View a month's usage using datetime for grouping and a list
        comprehension for the monthly total.
        """
        prefix = f"{year:04d}-{month:02d}"

        # list comprehension: filter this month's entries
        month_entries = [e for e in self.entries if e["date"].startswith(prefix)]

        # list comprehension: total litres for the month
        total_litres = sum(e["litres_used"] for e in month_entries)

        # group by day (datetime used to validate/format keys)
        by_day = defaultdict(float)
        for e in month_entries:
            day_key = datetime.strptime(e["date"], "%Y-%m-%d").strftime("%Y-%m-%d")
            by_day[day_key] += e["litres_used"]

        by_activity = defaultdict(float)
        for e in month_entries:
            by_activity[e["activity"]] += e["litres_used"]

        days_with_data = len(by_day) or 1
        average_daily = math.fsum(by_day.values()) / days_with_data

        return {
            "year": year,
            "month": month,
            "total_litres": round(total_litres, 2),
            "average_daily_litres": round(average_daily, 2),
            "days_logged": len(by_day),
            "by_day": dict(sorted(by_day.items())),
            "by_activity": dict(by_activity),
        }


class ConservationAdvisor:
    """
    Analyzes a UsageLog to compute averages, compare against recommended
    limits, suggest tips, and produce a conservation score (0-100).
    """

    TIPS = {
        "Bathing": "Switch to short showers (under 5 min) instead of baths — saves up to 40L per wash.",
        "Drinking": "Use a reusable bottle and avoid over-filling glasses to reduce waste.",
        "Washing": "Run washing machines and dishwashers only with full loads.",
        "Cooking": "Reuse vegetable-rinse water to water plants instead of pouring it away.",
        "Gardening": "Water plants early morning or evening to reduce evaporation loss.",
        "Cleaning": "Use a bucket instead of a running hose when washing vehicles or floors.",
        "Other": "Fix leaking taps promptly — a single drip can waste 15+ litres a day.",
    }

    def __init__(self, usage_log: UsageLog, recommended_limit: float = RECOMMENDED_DAILY_LIMIT):
        self.usage_log = usage_log
        self.recommended_limit = recommended_limit

    def average_daily_usage(self, year: int, month: int) -> float:
        report = self.usage_log.monthly_report(year, month)
        return report["average_daily_litres"]

    def compare_with_limit(self, year: int, month: int) -> dict:
        avg = self.average_daily_usage(year, month)
        difference = round(avg - self.recommended_limit, 2)
        status = "within_limit" if avg <= self.recommended_limit else "over_limit"
        percent = round((avg / self.recommended_limit) * 100, 1) if self.recommended_limit else 0
        return {
            "average_daily_litres": avg,
            "recommended_limit": self.recommended_limit,
            "difference": difference,
            "status": status,
            "percent_of_limit": percent,
        }

    def suggest_tips(self, year: int, month: int, top_n: int = 3) -> list[str]:
        """Suggest tips for the top water-consuming activities this month."""
        report = self.usage_log.monthly_report(year, month)
        by_activity = report["by_activity"]

        # sort activities by usage, descending
        ranked = sorted(by_activity.items(), key=lambda kv: kv[1], reverse=True)

        tips = []
        for activity, _litres in ranked[:top_n]:
            tip = self.TIPS.get(activity, "Track this activity closely to spot easy savings.")
            tips.append(f"[{activity}] {tip}")

        if not tips:
            tips.append("Log a few days of usage to unlock personalized conservation tips!")

        return tips

    def conservation_score(self, year: int, month: int) -> int:
        """
        A 0-100 score: 100 = well within the recommended limit,
        lower scores = usage far exceeds the recommended limit.
        """
        comparison = self.compare_with_limit(year, month)
        percent = comparison["percent_of_limit"]

        if percent <= 100:
            # Reward staying under budget; scale linearly up to 100
            score = 100 - max(0, (100 - percent) * 0.2)
        else:
            # Penalize overuse; every 10% over the limit costs 8 points
            over_by = percent - 100
            score = 100 - (over_by / 10) * 8

        return int(max(0, min(100, round(score))))

    def full_summary(self, year: int, month: int) -> dict:
        return {
            "comparison": self.compare_with_limit(year, month),
            "tips": self.suggest_tips(year, month),
            "conservation_score": self.conservation_score(year, month),
        }


# ---------- MongoDB aggregation-framework helpers (PyMongo) ----------

def aggregate_monthly_stats(user_id: str, year: int, month: int) -> dict:
    """
    Uses the MongoDB Aggregation Framework directly (as required) to compute:
      - monthly total usage
      - average daily usage
      - highest consumption activity
    """
    start = f"{year:04d}-{month:02d}-01"
    # crude end-of-month bound; good enough as a string upper bound since
    # dates are zero-padded "YYYY-MM-DD" strings (lexicographic == chronological)
    end = f"{year:04d}-{month:02d}-31"

    collection = DailyWaterLog._get_collection()

    total_pipeline = [
        {"$match": {"user_id": user_id, "date": {"$gte": start, "$lte": end}}},
        {"$group": {"_id": None, "total_litres": {"$sum": "$litres_used"}}},
    ]
    total_result = list(collection.aggregate(total_pipeline))
    total_litres = round(total_result[0]["total_litres"], 2) if total_result else 0.0

    avg_pipeline = [
        {"$match": {"user_id": user_id, "date": {"$gte": start, "$lte": end}}},
        {"$group": {"_id": "$date", "day_total": {"$sum": "$litres_used"}}},
        {"$group": {"_id": None, "avg_daily_usage": {"$avg": "$day_total"}}},
    ]
    avg_result = list(collection.aggregate(avg_pipeline))
    avg_daily = round(avg_result[0]["avg_daily_usage"], 2) if avg_result else 0.0

    top_activity_pipeline = [
        {"$match": {"user_id": user_id, "date": {"$gte": start, "$lte": end}}},
        {"$group": {"_id": "$activity", "total": {"$sum": "$litres_used"}}},
        {"$sort": {"total": DESCENDING}},
        {"$limit": 1},
    ]
    top_result = list(collection.aggregate(top_activity_pipeline))
    top_activity = top_result[0]["_id"] if top_result else None
    top_activity_total = round(top_result[0]["total"], 2) if top_result else 0.0

    return {
        "year": year,
        "month": month,
        "total_litres": total_litres,
        "average_daily_litres": avg_daily,
        "highest_consumption_activity": top_activity,
        "highest_consumption_activity_total": top_activity_total,
    }
