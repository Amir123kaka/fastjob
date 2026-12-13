from django import forms
from django.contrib.auth.models import User
from .models import Profile, Role, Skill, PortfolioItem, Education, WorkExperience, SocialLink, Review

class UserLoginForm(forms.Form):
    username = forms.CharField(
        required=True,
        label="نام کاربری",
        widget=forms.TextInput(attrs={'id': 'username-input', 'placeholder': 'نام کاربری خود را وارد کنید'}),
        error_messages={'required': 'وارد کردن نام کاربری الزامی است.'}
    )
    password = forms.CharField(
        required=True,
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={'id': 'password-input', 'placeholder': 'رمز عبور خود را وارد کنید'}),
        error_messages={'required': 'وارد کردن رمز عبور الزامی است.'}
    )

class UserRegisterForm(forms.Form):
    username = forms.CharField(
        required=True,
        label="نام کاربری",
        widget=forms.TextInput(
            attrs={'id': 'username-input', 'placeholder': 'نام کاربری شامل حروف، اعداد، علامات خاص'}
        ),
        error_messages={'required': 'انتخاب نام کاربری الزامی است'}
    )
    email = forms.EmailField(
        required=True,
        label="ایمیل",
        widget=forms.EmailInput(
            attrs={'id': 'username-input', 'placeholder': 'ایمیل خود را وارد کنید'}
        ),
        error_messages={'required': 'وارد کردن ایمیل الزامی است'}
    )
    full_name = forms.CharField(
        label="نام و نام خانوادگی",
        widget=forms.TextInput(
            attrs={'id': 'username-input', 'placeholder': 'نام و نام خانوادگی خود را وارد کنید (اسم بی فاصله)'}
        ),
    )
    password1 = forms.CharField(
        required=True,
        label="رمز عبور",
        widget=forms.PasswordInput(
            attrs={'id': 'username-input', 'placeholder': 'رمز عبور خود را وارد کنید'}
        ),
        error_messages={'required': 'انتخاب رمز عبور اجباری است'}
    )
    password2 = forms.CharField(
        required=True,
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(
            attrs={'id': 'username-input', 'placeholder': 'رمز عبور خود را تکرار کنید'}
        ),
        error_messages={'required': 'تکرار رمز عبور اجباری است'}
    )

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("رمز عبور ها مطابقت ندارند")

        return cleaned_data

class PasswordResetForm(forms.Form):
    password1 = forms.CharField(
        required=True,
        label="رمز عبور جدید",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'رمز عبور جدید را وارد کنید',
            'class': 'form-control'
        }),
        error_messages={'required': 'وارد کردن رمز عبور الزامی است'}
    )
    
    password2 = forms.CharField(
        required=True,
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'رمز عبور را تکرار کنید',
            'class': 'form-control'
        }),
        error_messages={'required': 'تکرار رمز عبور الزامی است'}
    )
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2:
            if password1 != password2:
                raise forms.ValidationError("رمز عبور و تکرار آن مطابقت ندارند")
            
            cleaned_data['password'] = password1
            
        return cleaned_data

class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        labels = {
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'email': 'ایمیل',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'نام خود را وارد کنید',
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'نام خانوادگی',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'example@email.com',
            }),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            qs = User.objects.filter(email=email).exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError('این ایمیل قبلاً استفاده شده است.')
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['avatar', 'bio', 'phone_number', 'skills', 'role']
        labels = {
            'avatar': 'تصویر پروفایل',
            'bio': 'درباره من',
            'phone_number': 'شماره تماس',
            'skills': 'مهارت‌ها',
            'role': 'نقش',
        }
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'form-file',
                'accept': 'image/*',
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 5,
                'placeholder': 'درباره خودت، تجربه‌هات و تخصص‌هات بنویس...',
                'maxlength': 500,
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '09xxxxxxxxx',
                'maxlength': 11,
                'inputmode': 'numeric',
                'dir': 'ltr',
            }),
            'skills': forms.CheckboxSelectMultiple(),
            'role': forms.Select(attrs={'class': 'form-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['skills'].queryset = Skill.objects.all().order_by('name')

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        if phone:
            phone = phone.replace(' ', '').replace('-', '')

            if not phone.startswith('09'):
                raise forms.ValidationError('شماره تماس باید با ۰۹ شروع شود.')

            if len(phone) != 11:
                raise forms.ValidationError('شماره تماس باید ۱۱ رقم باشد.')

            if not phone.isdigit():
                raise forms.ValidationError('شماره تماس فقط می‌تواند عدد باشد.')

            qs = Profile.objects.filter(phone_number=phone).exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError('این شماره تماس قبلاً ثبت شده است.')

        return phone

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            if avatar.size > 100 * 1024 * 1024:
                raise forms.ValidationError('حجم تصویر نباید بیشتر از ۲ مگابایت باشد.')

            valid_types = ['image/jpeg', 'image/png', 'image/webp', 'image/jpg']
            if hasattr(avatar, 'content_type') and avatar.content_type not in valid_types:
                raise forms.ValidationError('فقط فرمت‌های JPG، PNG و WebP مجاز هستند.')

            return avatar

    def clean_bio(self):
        bio = self.cleaned_data.get('bio', '')
        if bio and len(bio) < 10:
            raise forms.ValidationError('درباره من باید حداقل ۱۰ کاراکتر باشد.')
        return bio

class PortfolioItemForm(forms.ModelForm):
    class Meta:
        model = PortfolioItem
        fields = [
            'title', 'description', 'item_type',
            'file', 'external_url', 'thumbnail',
            'tags', 'is_featured', 'is_public',
        ]
        labels = {
            'title': 'عنوان',
            'description': 'توضیحات',
            'item_type': 'نوع نمونه‌کار',
            'file': 'فایل (تصویر یا ویدیو)',
            'external_url': 'لینک خارجی',
            'thumbnail': 'تصویر شاخص (اختیاری)',
            'tags': 'تگ‌ها',
            'is_featured': 'نمونه‌کار شاخص',
            'is_public': 'نمایش در پروفایل عمومی',
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً طراحی پنل کاربری فروشگاه',
                'maxlength': 150,
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 4,
                'placeholder': 'توضیح کوتاه درباره این پروژه، تکنولوژی‌ها و نتیجه‌اش...',
                'maxlength': 1000,
            }),
            'item_type': forms.RadioSelect(),
            'file': forms.FileInput(attrs={
                'class': 'form-file',
                'accept': 'image/*,video/*',
            }),
            'external_url': forms.URLInput(attrs={
                'class': 'form-input',
                'placeholder': 'https://example.com',
                'dir': 'ltr',
            }),
            'thumbnail': forms.FileInput(attrs={
                'class': 'form-file',
                'accept': 'image/*',
            }),
            'tags': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Django, Python, React',
            }),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        item_type = cleaned.get('item_type')
        file = cleaned.get('file')
        url = cleaned.get('external_url')

        if item_type in ('image', 'video') and not file and not self.instance.pk:
            raise forms.ValidationError('برای این نوع، باید فایل آپلود کنی.')

        if item_type == 'link' and not url:
            raise forms.ValidationError('برای نوع لینک، باید آدرس URL رو وارد کنی.')

        if file:
            if item_type == 'image' and file.size > 50 * 1024 * 1024:
                raise forms.ValidationError('حجم تصویر نباید بیشتر از ۵۰ مگابایت باشد.')
            if item_type == 'video' and file.size > 100 * 1024 * 1024:
                raise forms.ValidationError('حجم ویدیو نباید بیشتر از ۱۰۰ مگابایت باشد.')

        return cleaned

    def save(self, commit=True):
        item = super().save(commit=False)
        if self.user:
            item.user = self.user
        if commit:
            item.save()
        return item

class EducationForm(forms.ModelForm):
    class Meta:
        model = Education
        fields = ['degree', 'field_of_study', 'institution',
                  'start_year', 'end_year', 'is_current', 'description']
        widgets = {
            'degree': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً کارشناسی',
            }),
            'field_of_study': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً مهندسی کامپیوتر',
            }),
            'institution': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً دانشگاه تهران',
            }),
            'start_year': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': '1395',
                'min': 1300, 'max': 1500,
            }),
            'end_year': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': '1399',
                'min': 1300, 'max': 1500,
            }),
            'is_current': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'description': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 3,
                'placeholder': 'توضیحات تکمیلی (اختیاری)',
            }),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_year')
        end = cleaned.get('end_year')
        is_current = cleaned.get('is_current')

        if not is_current and not end:
            raise forms.ValidationError('اگه در حال تحصیل نیستی، سال پایان رو وارد کن.')
        if start and end and start > end:
            raise forms.ValidationError('سال شروع نمی‌تونه بعد از سال پایان باشه.')
        return cleaned


class WorkExperienceForm(forms.ModelForm):
    class Meta:
        model = WorkExperience
        fields = ['position', 'company', 'location',
                  'start_date', 'end_date', 'is_current', 'description']
        widgets = {
            'position': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً توسعه‌دهنده بک‌اند',
            }),
            'company': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً شرکت فناوری',
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً تهران',
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-input',
                'type': 'date',
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-input',
                'type': 'date',
            }),
            'is_current': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'description': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 4,
                'placeholder': 'توضیح وظایف و دستاوردها',
            }),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')
        is_current = cleaned.get('is_current')

        if not is_current and not end:
            raise forms.ValidationError('اگه در حال کار نیستی، تاریخ پایان رو وارد کن.')
        if start and end and start > end:
            raise forms.ValidationError('تاریخ شروع نمی‌تونه بعد از تاریخ پایان باشه.')
        return cleaned


class SocialLinkForm(forms.ModelForm):
    class Meta:
        model = SocialLink
        fields = ['link_type', 'title', 'url']
        widgets = {
            'link_type': forms.Select(attrs={'class': 'form-input'}),
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً پروژه‌های من',
            }),
            'url': forms.URLInput(attrs={
                'class': 'form-input',
                'placeholder': 'https://github.com/username',
                'dir': 'ltr',
            }),
        }

class ReviewForm(forms.ModelForm):
    rating = forms.ChoiceField(
        choices=Review.RATING_CHOICES,
        widget=forms.RadioSelect(),
        label='امتیاز',
    )

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        labels = {
            'comment': 'نظر شما (اختیاری)',
        }
        widgets = {
            'comment': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 4,
                'placeholder': 'تجربه‌ی خودت رو با این فریلنسر بنویس...',
                'maxlength': 1000,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)