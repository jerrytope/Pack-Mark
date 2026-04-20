from django.contrib import admin
from .models import Investor, InvestmentProfile, PaymentRecord

admin.site.register(Investor)
admin.site.register(InvestmentProfile)
admin.site.register(PaymentRecord)
