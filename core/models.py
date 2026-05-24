from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class SiteSettings(models.Model):
    landing_image = models.ImageField(upload_to='landing/', blank=True, null=True)
    whatsapp_group_link = models.URLField(default='https://chat.whatsapp.com/example')
    min_withdrawal = models.DecimalField(max_digits=10, decimal_places=2, default=500)
    withdrawal_time = models.CharField(max_length=100, default='24-48 hours')
    withdrawal_fee = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    admin_whatsapp = models.CharField(max_length=20, default='+1234567890')
    easypaisa_account = models.CharField(max_length=50, default='1234567890')
    easypaisa_name = models.CharField(max_length=100, default='Admin Name')
    jazzcash_account = models.CharField(max_length=50, default='0987654321')
    jazzcash_name = models.CharField(max_length=100, default='Admin Name')
    bank_name = models.CharField(max_length=100, default='Bank Name')
    bank_account = models.CharField(max_length=50, default='0000000000')
    bank_account_name = models.CharField(max_length=100, default='Admin Name')
    
    # Editable landing page stats (overrides real database counts)
    landing_total_users = models.IntegerField(default=0, help_text="Displayed as 'Users Joined' on landing page")
    landing_total_withdrawn = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Displayed as 'Withdrawals Paid' (PKR)")
    landing_total_ads_watched = models.IntegerField(default=0, help_text="Displayed as 'Ads Watched'")
    landing_active_plans = models.IntegerField(default=0, help_text="Displayed as 'Active Plans'")
    
    def __str__(self):
        return "Site Settings"
    
    class Meta:
        verbose_name_plural = "Site Settings"

class Package(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.IntegerField()
    daily_ads = models.IntegerField(default=3, help_text="Number of ads user can watch per day")
    withdrawal_min = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Minimum withdrawal for this package")
    withdrawal_max = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Maximum withdrawal for this package")
    referral_bonus = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Percentage of package price given to referrer")
    earning_details = models.TextField(blank=True, help_text="Extra info about earnings")
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} - {self.price} PKR"

class Ad(models.Model):
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='ads')
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to='ads/', help_text="Upload image ad (required)")
    external_url = models.URLField(blank=True, null=True, help_text="Destination URL (optional)")
    order = models.IntegerField(default=0, help_text="Order in which ads appear")
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.package.name} - {self.title}"

class UserPackage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='packages')
    package = models.ForeignKey(Package, on_delete=models.CASCADE)
    purchased_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    last_reset_date = models.DateField(default=timezone.now)
    ads_watched_today = models.IntegerField(default=0)
    referred_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='referrals')
    
    def __str__(self):
        return f"{self.user.username} - {self.package.name}"
    
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    def reset_daily_ads(self):
        today = timezone.now().date()
        if self.last_reset_date < today:
            self.ads_watched_today = 0
            self.last_reset_date = today
            self.save()

class AdWatch(models.Model):
    user_package = models.ForeignKey(UserPackage, on_delete=models.CASCADE)
    ad = models.ForeignKey(Ad, on_delete=models.CASCADE)
    watched_at = models.DateTimeField(auto_now_add=True)
    watched_date = models.DateField(default=timezone.now)
    earned_amount = models.DecimalField(max_digits=10, decimal_places=2, default=5.00)
    
    class Meta:
        unique_together = ('user_package', 'ad', 'watched_date')
    
    def save(self, *args, **kwargs):
        self.watched_date = timezone.now().date()
        super().save(*args, **kwargs)

class Deposit(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=50)
    transaction_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.amount} PKR"

class Withdrawal(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=50)
    account_number = models.CharField(max_length=50)
    status = models.CharField(max_length=20, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.amount} PKR"

class UserBalance(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='balance')
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    def __str__(self):
        return f"{self.user.username}: {self.balance} PKR"