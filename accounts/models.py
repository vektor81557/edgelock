from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


class JournalEntry(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='journal_entries')
    title       = models.CharField(max_length=200)
    note        = models.TextField(max_length=500)
    image       = models.ImageField(upload_to='journal/%Y/%m/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.user.username} — {self.title}"


class TradingRule(models.Model):
    user             = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trading_rules')
    main_rule        = models.TextField(max_length=500)
    alternative_rule = models.TextField(max_length=500, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    is_locked        = models.BooleanField(default=False)
    lock_date        = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def unlock_if_expired(self):
        if self.is_locked and self.lock_date:
            if timezone.now() >= self.lock_date + timedelta(days=30):
                self.is_locked = False
                self.lock_date = None
                self.save()

    def days_remaining(self):
        if self.is_locked and self.lock_date:
            expiry    = self.lock_date + timedelta(days=30)
            remaining = (expiry - timezone.now()).days
            return max(remaining, 0)
        return 0

    def __str__(self):
        status = 'Locked' if self.is_locked else 'Unlocked'
        return f"{self.user.username} — {self.main_rule[:40]} [{status}]"


class TradeSession(models.Model):
    user             = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trade_sessions')
    date             = models.DateTimeField(auto_now_add=True)
    total_rules      = models.PositiveIntegerField()
    followed_rules   = models.PositiveIntegerField()
    percentage_score = models.DecimalField(max_digits=5, decimal_places=2)
    rules_followed   = models.ManyToManyField(
                            TradingRule,
                            blank=True,
                            related_name='sessions'
                       )

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.user.username} — {self.date:%Y-%m-%d} — {self.percentage_score}%"