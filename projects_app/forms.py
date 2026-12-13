from django import forms
from .models import Proposal, Project, Settlement

class ProposalForm(forms.ModelForm):
    class Meta:
        model = Proposal
        fields = ['proposed_price', 'estimated_days', 'description']
        labels = {
            'proposed_price': 'قیمت پیشنهادی',
            'estimated_days': 'زمان تخمینی',
            'description': 'توضیحات پیشنهاد',
        }
        widgets = {
            'proposed_price': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً ۵,۰۰۰,۰۰۰',
                'min': 1000,
            }),
            'estimated_days': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً ۱۴',
                'min': 1,
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 6,
                'placeholder': 'توضیحات پیشنهاد خود را وارد کنید...',
                'maxlength': 1000,
            }),
        }

    def clean_proposed_price(self):
        price = self.cleaned_data.get('proposed_price')
        if price and price < 1000:
            raise forms.ValidationError('حداقل مبلغ پیشنهادی ۱٬۰۰۰ تومان است.')
        return price

    def clean_estimated_days(self):
        days = self.cleaned_data.get('estimated_days')
        if days and days > 365:
            raise forms.ValidationError('مدت زمان نمی‌تواند بیش از ۳۶۵ روز باشد.')
        return days

class ProjectForm(forms.ModelForm):
    status = forms.ChoiceField(
        label='وضعیت پروژه',
        choices=[
            ('draft', 'پیش‌نویس (ذخیره بدون انتشار)'),
            ('published', 'منتشر شده (فریلنسرها می‌بینن)'),
            ('cancelled', 'لغو شده'),
        ],
        initial='draft',
        widget=forms.RadioSelect(attrs={
            'class': 'status-radio',
        }),
    )

    class Meta:
        model = Project
        fields = [
            'title',
            'description',
            'category',
            'min_price',
            'max_price',
            'deadline',
            'is_urgent',
        ]
        labels = {
            'title': 'عنوان پروژه',
            'description': 'توضیحات پروژه',
            'category': 'دسته‌بندی',
            'min_price': 'حداقل بودجه (تومان)',
            'max_price': 'حداکثر بودجه (تومان)',
            'deadline': 'مهلت انجام (روز)',
            'is_urgent': 'پروژه فوری است',
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً طراحی سایت فروشگاهی',
                'maxlength': 200,
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 6,
                'placeholder': 'توضیح کامل درباره پروژه، نیازمندی‌ها و انتظارات...',
            }),
            'category': forms.Select(attrs={
                'class': 'form-input',
            }),
            'min_price': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً 1,000,000',
                'min': 0,
            }),
            'max_price': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً 5,000,000',
                'min': 0,
            }),
            'deadline': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً 14',
                'min': 1,
                'max': 365,
            }),
            'is_urgent': forms.CheckboxInput(attrs={
                'class': 'form-checkbox',
            }),
        }

    def clean(self):
        cleaned = super().clean()
        min_price = cleaned.get('min_price')
        max_price = cleaned.get('max_price')
        status = cleaned.get('status')

        if min_price and max_price and min_price > max_price:
            raise forms.ValidationError(
                'حداقل بودجه نمی‌تواند بیشتر از حداکثر بودجه باشد.'
            )

        if status == 'published' and (not min_price or not max_price):
            raise forms.ValidationError(
                'برای انتشار پروژه، باید حداقل و حداکثر بودجه را وارد کنید.'
            )
        
        return cleaned

class SettlementForm(forms.ModelForm):
    class Meta:
        model = Settlement
        fields = ['card_number', 'card_holder', 'bank_name', 'amount', 'note']
        labels = {
            'card_number': 'شماره کارت',
            'card_holder': 'نام صاحب کارت',
            'bank_name': 'نام بانک',
            'amount': 'مبلغ نهایی پروژه (تومان)',
            'note': 'توضیحات (اختیاری)',
        }
        widgets = {
            'card_number': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً 6037-9911-1234-5678',
                'maxlength': 19,
                'dir': 'ltr',
            }),
            'card_holder': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'نام و نام خانوادگی',
            }),
            'bank_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'مثلاً بانک ملی',
            }),
            'amount': forms.NumberInput(attrs={
                'class': 'form-input',
                'min': 1000,
                'id': 'id_amount',
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-input form-textarea',
                'rows': 3,
                'placeholder': 'توضیح اضافه...',
            }),
        }

    def clean_card_number(self):
        card = self.cleaned_data.get('card_number', '').replace('-', '').replace(' ', '')
        if not card.isdigit() or len(card) != 16:
            raise forms.ValidationError('شماره کارت باید ۱۶ رقم باشد.')
        return card

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount and amount < 1000:
            raise forms.ValidationError('مبلغ نمی‌تواند کمتر از ۱٬۰۰۰ تومان باشد.')
        return amount