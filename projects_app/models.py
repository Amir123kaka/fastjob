from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'دسته بندی'
        verbose_name_plural = 'دسته بندی ها'

class Project(models.Model):
    ALLOWED_TRANSITIONS = {
        'draft': ['published', 'cancelled'],
        'published': ['in_progress', 'cancelled'],
        'in_progress': ['completed', 'cancelled'],
        'completed': [],
        'cancelled': ['draft', 'published'],
    }

    STATUS_META = {
        'draft': {'label': 'پیش‌نویس', 'color': 'gray', 'icon': 'bi-file-earmark'},
        'published': {'label': 'منتشر شده', 'color': 'blue', 'icon': 'bi-broadcast'},
        'in_progress': {'label': 'در حال انجام', 'color': 'orange', 'icon': 'bi-hourglass-split'},
        'completed': {'label': 'تکمیل شده', 'color': 'green', 'icon': 'bi-check-circle'},
        'cancelled': {'label': 'لغو شده', 'color': 'red', 'icon': 'bi-x-circle'},
    }
     
    PROJECT_STATUS_CHOICES = (
        ('draft', 'پیش‌نویس'),
        ('published', 'منتشر شده'),
        ('in_progress', 'در حال انجام'),
        ('completed', 'تکمیل شده'),
        ('cancelled', 'لغو شده'),
    )

    title = models.CharField(max_length=200, null=False, blank=False)
    description = models.TextField(null=False, blank=False)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='projects')
    status = models.CharField(max_length=20, choices=PROJECT_STATUS_CHOICES, default='draft')
    min_price = models.PositiveIntegerField(default=0, help_text="حداقل بودجه به تومان")
    max_price = models.PositiveIntegerField(default=0, help_text="حداکثر بودجه به تومان")
    deadline = models.PositiveIntegerField(
        default=7,
        validators=[
            MinValueValidator(1, message='مهلت تحویل پروژه حداقل ۱ روز است'),
            MaxValueValidator(365, message='مهلت تحویل پروژه حداکثر ۱ سال است')
        ],
        help_text="مهلت تحویل بر اساس روز"
    )

    client = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owned_projects',
        help_text="کارفرمای پروژه"
    )
    freelancer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_projects',
        help_text="فریلنسر منتخب پروژه"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_urgent = models.BooleanField(default=False, help_text="آیا پروژه فوری است؟")
    proposals_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['category', 'status']),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.min_price > self.max_price:
            raise ValidationError({
                'min_price': 'حداقل قیمت نمی‌تواند از حداکثر قیمت بیشتر باشد.',
                'max_price': 'حداکثر قیمت نمی‌تواند از حداقل قیمت کمتر باشد.'
            })

        if self.status == 'in_progress' and not self.freelancer:
            raise ValidationError({
                'status': 'پروژه در حال انجام باید یک فریلنسر داشته باشد.'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def allowed_next_statuses(self):
        return [
            (s, dict(self.STATUS_META[s]))
            for s in self.ALLOWED_TRANSITIONS.get(self.status, [])
        ]

    def can_transition_to(self, new_status):
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, [])

    @property
    def status_info(self):
        return self.STATUS_META.get(self.status, {})

    @property
    def budget_range(self):
        if self.min_price == self.max_price:
            return f"{self.min_price:,} تومان"
        return f"{self.min_price:,} - {self.max_price:,} تومان"

    class Meta:
        verbose_name = 'پروژه'
        verbose_name_plural = 'پروژه ها'


class Proposal(models.Model):
    PROPOSAL_STATUS = (
        ('pending', 'در انتظار بررسی'),
        ('accepted', 'پذیرفته شده'),
        ('rejected', 'رد شده'),
    )

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='proposals')
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='proposals')
    proposed_price = models.PositiveIntegerField(help_text="قیمت پیشنهادی")
    estimated_days = models.PositiveIntegerField(help_text="زمان تخمینی بر حسب روز")
    description = models.TextField(default="")
    status = models.CharField(max_length=20, choices=PROPOSAL_STATUS, default='pending')
    responded_at = models.DateTimeField(null=True, blank=True)
    reject_reason = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['project', 'freelancer']
        verbose_name = 'پیشنهاد'
        verbose_name_plural = 'پیشنهاد ها'

    def __str__(self):
        return f"{self.freelancer.username} - {self.project.title}"

class Settlement(models.Model):
    STATUS_CHOICES = (
        ('pending', 'در انتظار تأیید کارفرما'),
        ('approved', 'تأیید شده توسط کارفرما'),
        ('paid', 'پرداخت شده'),
        ('rejected', 'رد شده'),
    )

    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name='settlement',
        verbose_name='پروژه'
    )
    freelancer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='settlements',
        verbose_name='فریلنسر'
    )
    card_number = models.CharField(max_length=20, verbose_name='شماره کارت')
    card_holder = models.CharField(max_length=100, verbose_name='نام صاحب کارت')
    bank_name = models.CharField(max_length=50, blank=True, verbose_name='نام بانک')
    amount = models.PositiveIntegerField(verbose_name='مبلغ کل (تومان)')
    site_fee = models.PositiveIntegerField(verbose_name='کارمزد سایت (تومان)')
    net_amount = models.PositiveIntegerField(verbose_name='مبلغ قابل پرداخت به فریلنسر (تومان)')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    note = models.TextField(blank=True, verbose_name='توضیحات')
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'تسویه‌حساب'
        verbose_name_plural = 'تسویه‌حساب‌ها'

    def __str__(self):
        return f"{self.project.title} - {self.freelancer.username}"

    def save(self, *args, **kwargs):
        self.site_fee = int(round(self.amount * 0.10))
        self.net_amount = self.amount - self.site_fee
        super().save(*args, **kwargs)

    @property
    def site_fee_percent(self):
        return 10
