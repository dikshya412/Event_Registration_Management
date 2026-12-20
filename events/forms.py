from django import forms
from .models import Event
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User 
from ERS.accounts.models import UserProfile
from datetime import datetime
from django.utils import timezone
from django_ckeditor_5.widgets import CKEditor5Widget

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            'title',
            'category',
            'description',
            'date',
            'time',
            'end_time',
            'venue',
            'capacity',
            'registration_deadline',
        ]
        widgets = {
            'description': CKEditor5Widget(config_name='default'),
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'end_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'capacity': forms.NumberInput(attrs={'min': 1}),
            'registration_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'},format='%Y-%m-%dT%H:%M'),
        }

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['end_time'].required = True

    def clean_capacity(self):
        capacity = self.cleaned_data.get('capacity')

        if capacity is not None and capacity < 1:
            raise forms.ValidationError('Capacity must be at least 1.')

        # When editing, don't allow capacity below current registrations
        if self.instance.pk and capacity is not None:
            registered = self.instance.registrations.count()
            if capacity < registered:
                raise forms.ValidationError(
                    f'{registered} students are already registered. '
                    f'Capacity cannot be lower than that.'
                )
        return capacity

    def clean(self):
        cleaned_data = super().clean()

        start_time = cleaned_data.get('time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time:
            if end_time <= start_time:
                self.add_error(
                    'end_time',
                    'End time must be later than the start time.'
                )

        event_date = cleaned_data.get('date')
        deadline = cleaned_data.get('registration_deadline')

        if deadline and event_date and start_time:
            event_start = timezone.make_aware(
                datetime.combine(event_date, start_time)
            )
            if deadline > event_start:
                self.add_error(
                    'registration_deadline',
                    'Registration deadline must be before the event starts.'
                )
        return cleaned_data


class ReportRangeForm(forms.Form):
    date_from = forms.DateField(required=False)
    date_to = forms.DateField(required=False)

    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get('date_from')
        date_to = cleaned_data.get('date_to')
        if date_from and date_to and date_from > date_to:
            raise forms.ValidationError(
                'The start date must be on or before the end date.'
            )
        return cleaned_data
        
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    onboarding_preference = forms.ChoiceField(
        choices=UserProfile.ONBOARDING_CHOICES,
        widget=forms.RadioSelect,
        required=True
    )
    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2',
        ]