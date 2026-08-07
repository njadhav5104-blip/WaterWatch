"""
api/views.py

DRF API views implementing:
    - User Registration/Login
    - Add / Update / Delete Water Usage
    - Get Daily Report
    - Get Monthly Report
    - Get Conservation Tips

Auth note: DRF's TokenAuthentication is bound to Django's own auth.User
model, while all app data (users/logs) lives in MongoDB via MongoEngine.
To bridge the two cleanly, registration creates BOTH:
  - a MongoEngine `WaterUser` document (source of truth for app data), and
  - a Django `auth.User` (only used to issue/validate DRF tokens).
"""

from datetime import datetime

from django.contrib.auth import authenticate
from django.contrib.auth.models import User as DjangoUser
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from api.logic import ConservationAdvisor, UsageLog, aggregate_monthly_stats
from api.models import WaterUser
from api.serializers import (
    AddUsageSerializer,
    LoginSerializer,
    RegisterSerializer,
    UpdateUsageSerializer,
)
from api.utils import InvalidDateError, InvalidUsageError, ReportGenerator


def _mongo_user_for(django_username: str) -> WaterUser:
    user = WaterUser.objects(username=django_username).first()
    if not user:
        django_user = DjangoUser.objects.filter(username=django_username).first()
        if django_user:
            user = WaterUser(
                username=django_user.username,
                email=django_user.email or f"{django_user.username}@example.com",
            )
            user.password = django_user.password or ""
            user.save()
        else:
            raise LookupError("No matching WaterWatch profile for this account.")
    return user


# ---------------- Auth ----------------

@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    if DjangoUser.objects.filter(username=data["username"]).exists():
        return Response({"error": "Username already taken."}, status=status.HTTP_400_BAD_REQUEST)
    if WaterUser.objects(email=data["email"]).first():
        return Response({"error": "Email already registered."}, status=status.HTTP_400_BAD_REQUEST)

    django_user = DjangoUser.objects.create_user(
        username=data["username"], email=data["email"], password=data["password"]
    )

    mongo_user = WaterUser(username=data["username"], email=data["email"])
    mongo_user.set_password(data["password"])
    mongo_user.save()

    token, _ = Token.objects.get_or_create(user=django_user)

    return Response(
        {"message": "Registration successful.", "token": token.key, "user": mongo_user.to_public_dict()},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    django_user = authenticate(username=data["username"], password=data["password"])
    if django_user is None:
        return Response({"error": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

    token, _ = Token.objects.get_or_create(user=django_user)
    mongo_user = _mongo_user_for(django_user.username)

    return Response(
        {
            "message": "Login successful.",
            "token": token.key,
            "user": mongo_user.to_public_dict() if mongo_user else None,
        }
    )


# ---------------- Water Usage CRUD ----------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_usage_view(request):
    serializer = AddUsageSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        mongo_user = _mongo_user_for(request.user.username)
    except LookupError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)

    usage_log = UsageLog(mongo_user.user_id)

    try:
        entry = usage_log.add_usage(
            activity=data["activity"],
            litres_used=data["litres_used"],
            date=data.get("date") or None,
        )
    except (InvalidUsageError, InvalidDateError) as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    return Response(entry, status=status.HTTP_201_CREATED)


@api_view(["PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def usage_detail_view(request, log_id):
    try:
        mongo_user = _mongo_user_for(request.user.username)
    except LookupError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)

    usage_log = UsageLog(mongo_user.user_id)

    if request.method == "PUT":
        serializer = UpdateUsageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            entry = usage_log.update_usage(
                log_id=log_id,
                activity=data.get("activity"),
                litres_used=data.get("litres_used"),
                date=data.get("date") or None,
            )
        except (InvalidUsageError, InvalidDateError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except LookupError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(entry)

    # DELETE
    try:
        usage_log.delete_usage(log_id)
    except LookupError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)
    return Response({"message": "Usage entry deleted."}, status=status.HTTP_200_OK)


# ---------------- Reports ----------------

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def daily_report_view(request):
    date_param = request.query_params.get("date") or datetime.utcnow().strftime("%Y-%m-%d")
    try:
        mongo_user = _mongo_user_for(request.user.username)
    except LookupError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)

    usage_log = UsageLog(mongo_user.user_id)

    try:
        report = usage_log.daily_report(date_param)
    except InvalidDateError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    return Response(report)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def monthly_report_view(request):
    now = datetime.utcnow()
    try:
        year = int(request.query_params.get("year", now.year))
        month = int(request.query_params.get("month", now.month))
    except (ValueError, TypeError):
        year, month = now.year, now.month

    try:
        mongo_user = _mongo_user_for(request.user.username)
    except LookupError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)

    usage_log = UsageLog(mongo_user.user_id)

    # Generate the report in a background thread (threading requirement),
    # then join with a bounded timeout so the HTTP response still returns.
    generator = ReportGenerator(build_fn=lambda: usage_log.monthly_report(year, month))
    generator.start()
    generator.join(timeout=5)

    if generator.error:
        return Response({"error": str(generator.error)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    report = generator.result or {}
    # Attach true MongoDB-aggregation-framework figures alongside the
    # in-memory computed report, per the requirement to use $group/$sum/$avg.
    report["aggregation_framework_stats"] = aggregate_monthly_stats(mongo_user.user_id, year, month)
    report["generated_in_seconds"] = generator.duration_seconds

    return Response(report)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def tips_view(request):
    now = datetime.utcnow()
    try:
        year = int(request.query_params.get("year", now.year))
        month = int(request.query_params.get("month", now.month))
    except (ValueError, TypeError):
        year, month = now.year, now.month

    try:
        mongo_user = _mongo_user_for(request.user.username)
    except LookupError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)

    usage_log = UsageLog(mongo_user.user_id)
    advisor = ConservationAdvisor(usage_log)

    return Response(advisor.full_summary(year, month))
