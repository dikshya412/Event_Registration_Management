from django import forms 
from .models import OrganizerRequest
from django.contrib.auth.models import User 
from django.core.validators import RegexValidator
class OrganizerRequestForm(forms.ModelForm):

    class Meta:
        model = OrganizerRequest
        fields = ['reason']

        widgets = {
            'reason':forms.Textarea(attrs={
                'rows':5,
                'placeholder':'Explain why you want to become an event organizer...'
            })
        }
        labels = {
            'reason':'why do you want to become an organizer?'
        }

class ProfileForm(forms.Form):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150,required=False)
    email = forms.EmailField(required=False)
    roll_number = forms.CharField(max_length=20, required=False)
    phone = forms.CharField(
        max_length=15,
        required=False,
        validators=[RegexValidator(
            r'^\d{10}$',
            'Enter a valid phone number (10 digits).'
        )]
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs) 
        self.user = user

    def clean_email(self):
        email = self.cleaned_data.get('email','').strip()
        # Another account must not already use this email 
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError('This email is already used by another account.')
        return email

    
        