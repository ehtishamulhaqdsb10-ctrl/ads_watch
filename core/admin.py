from django.contrib import admin
from django.utils.html import format_html
from .models import SiteSettings, Package, Ad, UserPackage, Deposit, Withdrawal, UserBalance

class AdInline(admin.TabularInline):
    model = Ad
    extra = 1
    fields = ('title', 'image', 'external_url', 'order')
    verbose_name = "Ad"
    verbose_name_plural = "Ads"

@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'duration_days', 'daily_ads', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)
    inlines = [AdInline]
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'price', 'duration_days', 'daily_ads', 'is_active')
        }),
        ('Withdrawal Limits', {
            'fields': ('withdrawal_min', 'withdrawal_max')
        }),
        ('Referral & Earnings', {
            'fields': ('referral_bonus', 'earning_details')
        }),
    )

@admin.register(Ad)
class AdAdmin(admin.ModelAdmin):
    list_display = ('title', 'package', 'order')
    list_filter = ('package',)
    search_fields = ('title',)

@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('General Settings', {
            'fields': ('landing_image', 'whatsapp_group_link', 'admin_whatsapp')
        }),
        ('Withdrawal Rules', {
            'fields': ('min_withdrawal', 'withdrawal_time', 'withdrawal_fee')
        }),
        ('Bank Details', {
            'fields': ('easypaisa_account', 'easypaisa_name', 'jazzcash_account', 'jazzcash_name', 'bank_name', 'bank_account', 'bank_account_name')
        }),
        ('Landing Page Stats (Manual Override)', {
            'fields': ('landing_total_users', 'landing_total_withdrawn', 'landing_total_ads_watched', 'landing_active_plans'),
            'description': 'These numbers will be shown on the landing page. Leave as 0 to use real database counts (not recommended).'
        }),
    )
    
    def has_add_permission(self, request):
        if self.model.objects.exists():
            return False
        return True

@admin.register(UserPackage)
class UserPackageAdmin(admin.ModelAdmin):
    list_display = ('user', 'package', 'purchased_at', 'expires_at', 'ads_watched_today')

@admin.register(Deposit)
class DepositAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'status', 'created_at')
    list_filter = ('status',)
    actions = ['approve_deposits']
    
    def approve_deposits(self, request, queryset):
        for deposit in queryset:
            if deposit.status == 'pending':
                deposit.status = 'approved'
                deposit.save()
                balance, _ = UserBalance.objects.get_or_create(user=deposit.user)
                balance.balance += deposit.amount
                balance.save()
        self.message_user(request, f"{queryset.count()} deposits approved.")
    approve_deposits.short_description = "Approve selected deposits"

@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'status', 'created_at')
    list_filter = ('status',)
    actions = ['approve_withdrawals']
    
    def approve_withdrawals(self, request, queryset):
        for wd in queryset:
            if wd.status == 'pending':
                balance = UserBalance.objects.get(user=wd.user)
                if balance.balance >= wd.amount:
                    balance.balance -= wd.amount
                    balance.save()
                    wd.status = 'approved'
                    wd.save()
        self.message_user(request, f"{queryset.count()} withdrawals approved.")
    approve_withdrawals.short_description = "Approve selected withdrawals"

@admin.register(UserBalance)
class UserBalanceAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance')
    search_fields = ('user__username',)