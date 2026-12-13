from django import forms
from .models import ContactMessage

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'phone', 'subject', 'message']
        labels = {
            'name': 'نام و نام خانوادگی',
            'email': 'ایمیل',
            'phone': 'شماره تماس (اختیاری)',
            'subject': 'موضوع',
            'message': 'پیام شما',
        }
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'نام خود را وارد کنید',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'example@email.com',
                'dir': 'ltr',
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '09xxxxxxxxx',
                'maxlength': 11,
                'dir': 'ltr',
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'موضوع پیام',
                'maxlength': 200,
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 6,
                'placeholder': 'پیام خود را با جزئیات بنویسید...',
                'maxlength': 2000,
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user and self.user.is_authenticated:
            self.fields['name'].initial = self.user.get_full_name() or self.user.username
            self.fields['email'].initial = self.user.email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone:
            phone = phone.replace(' ', '').replace('-', '')
            if not phone.isdigit():
                raise forms.ValidationError('شماره تماس فقط می‌تواند عدد باشد.')
            if len(phone) != 11:
                raise forms.ValidationError('شماره تماس باید ۱۱ رقم باشد.')
        return phone

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError('پیام باید حداقل ۱۰ کاراکتر باشد.')
        return message