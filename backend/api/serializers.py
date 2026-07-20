"""
api/serializers.py

DRF serializers for request validation. Actual persistence happens via
MongoEngine documents in api/models.py and api/logic.py, so these are
plain (non-ModelSerializer) serializers.
"""

from rest_framework import serializers

from api.models import ACTIVITY_CHOICES


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class AddUsageSerializer(serializers.Serializer):
    activity = serializers.ChoiceField(choices=ACTIVITY_CHOICES)
    # Accept as CharField so our own regex validator (api/utils.py) handles
    # the numeric + negative-number checks with a clear custom error.
    litres_used = serializers.CharField()
    date = serializers.CharField(required=False, allow_blank=True)


class UpdateUsageSerializer(serializers.Serializer):
    activity = serializers.ChoiceField(choices=ACTIVITY_CHOICES, required=False)
    litres_used = serializers.CharField(required=False)
    date = serializers.CharField(required=False, allow_blank=True)


class DailyLogOutSerializer(serializers.Serializer):
    id = serializers.CharField()
    user_id = serializers.CharField()
    activity = serializers.CharField()
    litres_used = serializers.FloatField()
    date = serializers.CharField()
    created_at = serializers.CharField()
