from django.db import models
from django.conf import settings

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('proposal_submitted', 'پیشنهاد جدید ثبت شد'),
        ('proposal_accepted', 'پیشنهاد پذیرفته شد'),
        ('proposal_rejected', 'پیشنهاد رد شد'),
        ('project_status_changed', 'وضعیت پروژه تغییر کرد'),
    )

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='دریافت‌کننده'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name='فرستنده'
    )
    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPES,
        verbose_name='نوع'
    )
    title = models.CharField(max_length=150, verbose_name='عنوان')
    message = models.TextField(verbose_name='متن')
    link = models.CharField(max_length=255, blank=True, verbose_name='لینک')
    is_read = models.BooleanField(default=False, verbose_name='خوانده شده')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'اعلان'
        verbose_name_plural = 'اعلان‌ها'
        indexes = [
            models.Index(fields=['recipient', 'is_read', '-created_at']),
        ]

    def __str__(self):
        return f"{self.recipient.username} - {self.title}"

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])


def create_notification(recipient, sender, notif_type, title, message, link=''):
    if recipient == sender:
        return None
    return Notification.objects.create(
        recipient=recipient,
        sender=sender,
        notification_type=notif_type,
        title=title,
        message=message,
        link=link,
    )
