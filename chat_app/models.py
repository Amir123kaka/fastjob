from django.db import models
from django.conf import settings


class ChatRoom(models.Model):
    ROOM_TYPES = (
        ('project', 'پروژه'),
        ('direct', 'مستقیم'),
    )

    project = models.OneToOneField(
        'projects_app.Project',
        on_delete=models.CASCADE,
        related_name='chat_room',
        verbose_name='پروژه',
        null=True,
        blank=True,
    )
    room_type = models.CharField(
        max_length=10,
        choices=ROOM_TYPES,
        default='project',
        verbose_name='نوع اتاق',
    )
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='client_chats',
        verbose_name='کاربر ۱'
    )
    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='freelancer_chats',
        verbose_name='کاربر ۲'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'اتاق چت'
        verbose_name_plural = 'اتاق‌های چت'
        constraints = [
            models.UniqueConstraint(
                fields=['client', 'freelancer'],
                condition=models.Q(room_type='direct'),
                name='unique_direct_room',
            )
        ]

    def __str__(self):
        if self.project:
            return f"چت {self.project.title}"
        return f"چت {self.client.username} ↔ {self.freelancer.username}"

    def has_access(self, user):
        return user == self.client or user == self.freelancer

    def other_user(self, user):
        return self.freelancer if user == self.client else self.client

    def last_message(self):
        return self.messages.order_by('-created_at').first()

    def unread_count_for(self, user):
        return self.messages.filter(is_read=False).exclude(sender=user).count()


class Message(models.Model):
    ATTACHMENT_TYPES = (
        ('image', 'عکس'),
        ('video', 'ویدیو'),
        ('file', 'فایل'),
    )

    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='اتاق'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='فرستنده'
    )
    text = models.TextField(blank=True, verbose_name='متن')
    attachment = models.FileField(
        upload_to='chat_attachments/%Y/%m/',
        blank=True,
        null=True,
        verbose_name='پیوست',
    )
    attachment_type = models.CharField(
        max_length=10,
        choices=ATTACHMENT_TYPES,
        blank=True,
        verbose_name='نوع پیوست',
    )
    attachment_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='نام اصلی فایل',
    )
    is_read = models.BooleanField(default=False, verbose_name='خوانده شده')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'پیام'
        verbose_name_plural = 'پیام‌ها'
        indexes = [
            models.Index(fields=['room', 'created_at']),
        ]

    def __str__(self):
        return f"{self.sender.username}: {self.text[:40] or self.attachment_name}"

    @property
    def is_image(self):
        return self.attachment_type == 'image'

    @property
    def is_video(self):
        return self.attachment_type == 'video'

    @property
    def is_file(self):
        return self.attachment_type == 'file'
    