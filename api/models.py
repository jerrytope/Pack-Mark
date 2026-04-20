from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


def _generate_account_number(email: str) -> str:
    """Same deterministic hash used in the React frontend."""
    h = 0
    for c in email:
        h = (h << 5) - h + ord(c)
        h &= 0xFFFFFFFF          # keep unsigned 32-bit
    if h >= 0x80000000:          # convert to signed
        h -= 0x100000000
    return str(abs(h)).zfill(10)[:10]


# ── Custom user manager ───────────────────────────────────────────────────────

class InvestorManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra)


# ── Models ────────────────────────────────────────────────────────────────────

class Investor(AbstractBaseUser, PermissionsMixin):
    PAYMENT_CHOICES = [("weekly", "Weekly"), ("monthly", "Monthly")]

    email          = models.EmailField(unique=True)
    full_name      = models.CharField(max_length=255, default="")
    phone          = models.CharField(max_length=30, default="")
    address        = models.TextField(default="")
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default="monthly")
    account_number = models.CharField(max_length=10, unique=True, blank=True)

    is_active  = models.BooleanField(default=True)
    is_staff   = models.BooleanField(default=False)  # True → admin user

    created_at = models.DateTimeField(auto_now_add=True)

    objects = InvestorManager()

    USERNAME_FIELD  = "email"
    REQUIRED_FIELDS = []

    def save(self, *args, **kwargs):
        if not self.account_number:
            self.account_number = _generate_account_number(self.email)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class InvestmentProfile(models.Model):
    investor             = models.OneToOneField(
        Investor, on_delete=models.CASCADE, related_name="investment_profile"
    )
    total_invested       = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_expected_return = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    bikes                = models.IntegerField(default=0)
    buses                = models.IntegerField(default=0)
    tricycles            = models.IntegerField(default=0)
    updated_at           = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.investor.email}"


class PaymentRecord(models.Model):
    investor      = models.ForeignKey(
        Investor, on_delete=models.CASCADE, related_name="payment_records"
    )
    period_number = models.IntegerField()
    amount        = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    paid_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["investor", "period_number"]
        ordering        = ["period_number"]

    def __str__(self):
        return f"{self.investor.email} – Period {self.period_number}"
