from rest_framework import serializers
from .models import Investor, InvestmentProfile, PaymentRecord


class InvestmentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model  = InvestmentProfile
        fields = ["total_invested", "total_expected_return", "bikes", "buses", "tricycles"]


class InvestorSerializer(serializers.ModelSerializer):
    has_payments = serializers.SerializerMethodField()

    class Meta:
        model  = Investor
        fields = [
            "id", "email", "full_name", "phone", "address",
            "payment_method", "account_number", "is_staff", "has_payments"
        ]

    def get_has_payments(self, obj):
        return obj.payment_records.exists()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model  = Investor
        fields = ["email", "full_name", "phone", "address", "payment_method", "password"]

    def validate_email(self, value):
        if Investor.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        investor = Investor(**validated_data)
        investor.set_password(password)
        investor.save()
        # Create an empty investment profile automatically
        InvestmentProfile.objects.create(investor=investor)
        return investor


class UpdateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Investor
        fields = ["full_name", "phone", "address", "payment_method"]


# Admin-facing: full investor data including profile + paid period list
class InvestorAdminSerializer(serializers.ModelSerializer):
    investment_profile = InvestmentProfileSerializer(read_only=True)
    paid_periods       = serializers.SerializerMethodField()
    paid_count         = serializers.SerializerMethodField()

    class Meta:
        model  = Investor
        fields = [
            "id", "email", "full_name", "phone", "address",
            "payment_method", "account_number",
            "investment_profile", "paid_periods", "paid_count",
        ]

    def get_paid_periods(self, obj):
        return list(obj.payment_records.values_list("period_number", flat=True))

    def get_paid_count(self, obj):
        return obj.payment_records.count()
