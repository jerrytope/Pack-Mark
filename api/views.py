from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404

from .models import Investor, InvestmentProfile, PaymentRecord
from .serializers import (
    InvestorSerializer,
    InvestorAdminSerializer,
    InvestmentProfileSerializer,
    RegisterSerializer,
    UpdateProfileSerializer,
)


# ── Public auth endpoints ─────────────────────────────────────────────────────

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            investor = serializer.save()
            token, _ = Token.objects.get_or_create(user=investor)
            return Response(
                {"token": token.key, "user": InvestorSerializer(investor).data},
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email    = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")
        user     = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user":  InvestorSerializer(user).data,
                "is_admin": user.is_staff,
            }
        )


# ── Investor profile endpoints ────────────────────────────────────────────────

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(InvestorSerializer(request.user).data)

    def put(self, request):
        original_payment_method = request.user.payment_method
        new_payment_method = request.data.get("payment_method")

        if new_payment_method and new_payment_method != original_payment_method:
            if request.user.payment_records.exists():
                return Response(
                    {"error": "Cannot change payment schedule after the first payment has been processed."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        serializer = UpdateProfileSerializer(
            request.user, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(InvestorSerializer(request.user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DashboardView(APIView):
    """Returns everything an investor needs for their dashboard in one call."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user    = request.user
        profile = getattr(user, "investment_profile", None)
        paid    = list(user.payment_records.values_list("period_number", flat=True))
        return Response(
            {
                "user":        InvestorSerializer(user).data,
                "profile":     InvestmentProfileSerializer(profile).data if profile else None,
                "paid_periods": paid,
            }
        )


# ── Admin-only endpoints ──────────────────────────────────────────────────────

class InvestorListView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        investors = (
            Investor.objects.filter(is_staff=False)
            .prefetch_related("payment_records")
            .select_related("investment_profile")
        )
        return Response(InvestorAdminSerializer(investors, many=True).data)


class InvestorDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request, pk):
        investor = get_object_or_404(Investor, pk=pk, is_staff=False)
        return Response(InvestorAdminSerializer(investor).data)


class InvestmentProfileUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    def put(self, request, pk):
        investor = get_object_or_404(Investor, pk=pk, is_staff=False)
        profile, _ = InvestmentProfile.objects.get_or_create(investor=investor)
        serializer = InvestmentProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TogglePaymentView(APIView):
    """Toggle a single period: if it exists → delete (unpaid), else → create (paid)."""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request, pk):
        investor      = get_object_or_404(Investor, pk=pk, is_staff=False)
        period_number = request.data.get("period_number")
        amount        = request.data.get("amount", 0)

        if period_number is None:
            return Response(
                {"error": "period_number is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        record = PaymentRecord.objects.filter(
            investor=investor, period_number=period_number
        ).first()

        if record:
            record.delete()
            return Response(
                {"status": "unpaid", "period_number": period_number}
            )

        PaymentRecord.objects.create(
            investor=investor, period_number=period_number, amount=amount
        )
        return Response({"status": "paid", "period_number": period_number})


class ResetPasswordView(APIView):
    """Admin endpoint to force reset an investor's password to 'PackMark'."""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request, pk):
        investor = get_object_or_404(Investor, pk=pk, is_staff=False)
        investor.set_password("PackMark")
        investor.save()
        return Response({"message": "Password successfully reset to 'PackMark'."})
