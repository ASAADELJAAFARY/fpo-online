import random
import string
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class VerificationCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=50) # 'registration' or 'action'
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    class Meta:
        verbose_name = "Codes de vérification"
    def is_valid(self):
        # Code is valid for 10 minutes
        return not self.is_used and timezone.now() < self.created_at + timedelta(minutes=10)

    @classmethod
    def generate_code(cls, user, purpose):
        # Invalidate old codes for this user and purpose
        cls.objects.filter(user=user, purpose=purpose, is_used=False).update(is_used=True)
        code = ''.join(random.choices(string.digits, k=6))
        return cls.objects.create(user=user, code=code, purpose=purpose)
