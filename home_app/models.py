from django.db import models
from django.conf import settings

class ContactMessage(models.Model):
    STATUS_CHOICES = (
        ('new', 'جدید'),
        ('read', 'خوانده شده'),
        ('replied', 'پاسخ داده شده'),
        ('archived', 'بایگانی'),
    )

    name = models.CharField(max_length=100, verbose_name='نام')
    email = models.EmailField(verbose_name='ایمیل')
    phone = models.CharField(max_length=15, blank=True, verbose_name='شماره تماس')
    subject = models.CharField(max_length=200, verbose_name='موضوع')
    message = models.TextField(max_length=2000, verbose_name='پیام')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='new',
        verbose_name='وضعیت'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='contact_messages',
        verbose_name='کاربر (اختیاری)'
    )
    admin_reply = models.TextField(blank=True, verbose_name='پاسخ ادمین')
    replied_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ پاسخ')
    replied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='replied_messages',
        verbose_name='پاسخ‌دهنده'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'پیام تماس'
        verbose_name_plural = 'پیام‌های تماس'

    def __str__(self):
        return f"{self.name} - {self.subject}"
    