from django import forms
from .models import Message


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['text', 'attachment']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'chat-input',
                'placeholder': 'پیامت رو بنویس...',
                'rows': 1,
                'maxlength': 2000,
            }),
            'attachment': forms.FileInput(attrs={
                'class': 'chat-file-input',
                'accept': 'image/*,video/*,.pdf,.doc,.docx,.zip,.rar,.txt',
            }),
        }

    def clean(self):
        cleaned = super().clean()
        text = (cleaned.get('text') or '').strip()
        attachment = cleaned.get('attachment')

        if not text and not attachment:
            raise forms.ValidationError('یا متن بنویس یا یک فایل پیوست کن.')

        if attachment:
            max_size = 100 * 1024 * 1024
            if attachment.size > max_size:
                raise forms.ValidationError('حجم فایل نباید بیشتر از ۱۰۰ مگابایت باشد.')

        return cleaned