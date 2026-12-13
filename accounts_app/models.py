from django.db import models
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from django.conf import settings
import os

User = get_user_model()


class Skill(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'مهارت'
        verbose_name_plural = 'مهارت ها'


class Role(models.Model):
    ROLE_TYPES = (
        ('client', 'کارفرما'),
        ('freelancer', 'فریلنسر'),
        ('both', 'هر دو'),
    )

    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    role_type = models.CharField(max_length=20, choices=ROLE_TYPES, default='both')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'نقش'
        verbose_name_plural = 'نقش ها'

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, related_name='profiles')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(blank=True, max_length=500)
    phone_number = models.CharField(max_length=11, blank=True, null=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name='profiles')
    is_identity_verified = models.BooleanField(default=True)
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0.0)
    total_projects = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.role.name if self.role else 'بدون نقش'}"

    @property
    def is_freelancer(self):
        return self.role and self.role.role_type in ['freelancer', 'both']

    @property
    def is_client(self):
        return self.role and self.role.role_type in ['client', 'both']
        
    @property
    def average_rating(self):
        from django.db.models import Avg
        result = self.user.received_reviews.filter(is_public=True).aggregate(avg=Avg('rating'))
        return round(result['avg'] or 0, 1)

    @property
    def reviews_count(self):
        return self.user.received_reviews.filter(is_public=True).count()

    class Meta:
        verbose_name = 'پروفایل'
        verbose_name_plural = 'پروفایل ها'

def portfolio_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{slugify(instance.title)[:30]}_{instance.user.id}.{ext}"

    return f'portfolio/{instance.user.id}/{filename}'

class PortfolioItem(models.Model):
    ITEM_TYPE = (
        ('image', 'تصویر'),
        ('video', 'ویدیو'),
        ('link', 'لینک'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portfolio_items', verbose_name='فریلنسر')
    title = models.CharField(max_length=150, verbose_name='عنوان')
    description = models.TextField(max_length=1000, blank=True, verbose_name='توضیحات')
    item_type = models.CharField(max_length=10, choices=ITEM_TYPE, default='image', verbose_name='نوع')

    file = models.FileField(upload_to=portfolio_upload_path, blank=True, null=True, verbose_name='فایل')
    external_url = models.URLField(blank=True, verbose_name='لینک خارجی')
    thumbnail = models.ImageField(upload_to='portfolio/thumbs/', blank=True, null=True, verbose_name='تصویر شاخص')

    tags = models.CharField(max_length=200, blank=True, verbose_name='تگ ها', help_text='با کاما جدا کنید , : Word, Powerpoint, Excel')

    is_featured = models.BooleanField(default=False, verbose_name='پروژه شاخص')
    is_public = models.BooleanField(default=True, verbose_name='نمایش عمومی')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', 'order', '-created_at']
        verbose_name = 'نمونه کار'
        verbose_name_plural = 'نمونه کار ها'
        indexes = [
            models.Index(fields=['user', '-is_featured', '-created_at'])
        ]

    def __str__(self):
        return f"{self.user.username} - {self.title}"

    @property
    def tags_list(self):
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(',') if t.strip()]

    @property
    def is_video(self):
        return self.item_type == 'video'

    @property
    def is_image(self):
        return self.item_type == 'image'

    @property
    def is_link(self):
        return self.item_type == 'link'
    
class Education(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='educations',
    )
    degree = models.CharField(max_length=150, verbose_name='مدرک')
    field_of_study = models.CharField(max_length=150, verbose_name='رشته تحصیلی')
    institution = models.CharField(max_length=200, verbose_name='موسسه/دانشگاه')
    start_year = models.PositiveIntegerField(verbose_name='سال شروع')
    end_year = models.PositiveIntegerField(null=True, blank=True, verbose_name='سال پایان')
    is_current = models.BooleanField(default=False, verbose_name='در حال تحصیل')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_year', 'order']
        verbose_name = 'تحصیلات'
        verbose_name_plural = 'تحصیلات'

    def __str__(self):
        return f"{self.user.username} - {self.degree}"


class WorkExperience(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='work_experiences',
    )
    position = models.CharField(max_length=150, verbose_name='سمت')
    company = models.CharField(max_length=200, verbose_name='شرکت/کارفرما')
    location = models.CharField(max_length=150, blank=True, verbose_name='مکان')
    start_date = models.DateField(verbose_name='تاریخ شروع')
    end_date = models.DateField(null=True, blank=True, verbose_name='تاریخ پایان')
    is_current = models.BooleanField(default=False, verbose_name='در حال کار')
    description = models.TextField(blank=True, verbose_name='توضیحات و دستاوردها')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', 'order']
        verbose_name = 'سابقه کاری'
        verbose_name_plural = 'سوابق کاری'

    def __str__(self):
        return f"{self.user.username} - {self.position}"


class SocialLink(models.Model):
    LINK_TYPES = (
        ('github', 'GitHub'),
        ('linkedin', 'LinkedIn'),
        ('website', 'وب‌سایت'),
        ('twitter', 'Twitter / X'),
        ('instagram', 'Instagram'),
        ('telegram', 'Telegram'),
        ('youtube', 'YouTube'),
        ('other', 'سایر'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='social_links',
    )
    link_type = models.CharField(max_length=20, choices=LINK_TYPES, verbose_name='نوع')
    title = models.CharField(max_length=100, blank=True, verbose_name='عنوان (اختیاری)')
    url = models.URLField(verbose_name='آدرس')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'لینک'
        verbose_name_plural = 'لینک‌ها'

    def __str__(self):
        return f"{self.user.username} - {self.get_link_type_display()}"

    @property
    def icon(self):
        icons = {
            'github': 'fa-brands fa-github',
            'linkedin': 'fa-brands fa-linkedin',
            'website': 'fa fa-globe',
            'twitter': 'fa-brands fa-x-twitter',
            'instagram': 'fa-brands fa-instagram',
            'telegram': 'fa-brands fa-telegram',
            'youtube': 'fa-brands fa-youtube',
            'other': 'fa fa-link',
        }
        return icons.get(self.link_type, 'fa-solid fa-link')

    @property
    def display_name(self):
        if self.title:
            return self.title
        return self.get_link_type_display()

class Invitation(models.Model):
    STATUS_CHOICES = (
        ('pending', 'در انتظار پاسخ'),
        ('accepted', 'پذیرفته شده'),
        ('declined', 'رد شده'),
    )

    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_invitations',
        verbose_name='فرستنده'
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_invitations',
        verbose_name='دریافت‌کننده'
    )
    project = models.ForeignKey(
        'projects_app.Project',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='invitations',
        verbose_name='پروژه مرتبط'
    )
    message = models.TextField(verbose_name='متن دعوت‌نامه')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending',
        verbose_name='وضعیت'
    )
    is_read = models.BooleanField(default=False, verbose_name='خوانده شده')
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'دعوت‌نامه'
        verbose_name_plural = 'دعوت‌نامه‌ها'
        unique_together = ['from_user', 'to_user', 'project']

    def __str__(self):
        return f"{self.from_user.username} → {self.to_user.username}"

class Review(models.Model):
    RATING_CHOICES = [
        (1, '⭐'),
        (2, '⭐⭐'),
        (3, '⭐⭐⭐'),
        (4, '⭐⭐⭐⭐'),
        (5, '⭐⭐⭐⭐⭐'),
    ]

    project = models.OneToOneField(
        'projects_app.Project',
        on_delete=models.CASCADE,
        related_name='review',
        verbose_name='پروژه',
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='given_reviews',
        verbose_name='نظر دهنده',
    )
    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_reviews',
        verbose_name='فریلنسر',
    )
    rating = models.PositiveSmallIntegerField(
        choices=RATING_CHOICES,
        verbose_name='امتیاز',
    )
    comment = models.TextField(
        max_length=1000,
        blank=True,
        verbose_name='نظر',
    )
    is_public = models.BooleanField(default=True, verbose_name='نمایش عمومی')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'نظر'
        verbose_name_plural = 'نظرات'

    def __str__(self):
        return f"{self.reviewer.username} → {self.freelancer.username} ({self.rating}⭐)"