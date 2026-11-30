from datetime import datetime, timedelta

from django import forms
from django.utils import timezone

from .models import Workshop, WorkshopProposal


class WorkshopForm(forms.ModelForm):
    class Meta:
        model = Workshop
        fields = (
            'title',
            'category',
            'speaker_name',
            'speaker_email',
            'session_date',
            'start_time',
            'duration_hours',
            'venue',
            'seat_limit',
            'description',
        )
        widgets = {
            'session_date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'duration_hours': forms.NumberInput(attrs={'step': '0.5', 'min': '0.5', 'max': '12.0'}),
            'seat_limit': forms.NumberInput(attrs={'min': '1', 'max': '500'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 4:
            raise forms.ValidationError('Workshop title must be at least 4 characters long.')
        return title

    def clean_speaker_name(self):
        name = self.cleaned_data['speaker_name'].strip()
        if len(name) < 2:
            raise forms.ValidationError('Please enter the speaker name.')
        return name

    def clean_venue(self):
        venue = self.cleaned_data['venue'].strip()
        if len(venue) < 2:
            raise forms.ValidationError('Please enter a valid campus venue or lab.')
        return venue

    def clean_description(self):
        desc = self.cleaned_data['description'].strip()
        if len(desc) < 15:
            raise forms.ValidationError('Description should be at least 15 characters long.')
        return desc

    def clean_seat_limit(self):
        seats = self.cleaned_data['seat_limit']
        if seats <= 0:
            raise forms.ValidationError('Seat capacity must be a positive number.')
        if self.instance.pk and seats < self.instance.registered_seats:
            raise forms.ValidationError(
                f'Seat capacity cannot be reduced below {self.instance.registered_seats} already registered participants.'
            )
        return seats

    def clean(self):
        cleaned = super().clean()
        session_date = cleaned.get('session_date')
        start_time = cleaned.get('start_time')
        duration = cleaned.get('duration_hours')

        today = timezone.localdate()
        if session_date:
            is_new = self.instance.pk is None
            date_changed = not is_new and session_date != self.instance.session_date
            if (is_new or date_changed) and session_date < today:
                self.add_error('session_date', 'Session date cannot be set in the past.')

            if session_date == today and start_time:
                now_time = timezone.localtime().time()
                if (is_new or date_changed) and start_time < now_time:
                    self.add_error('start_time', 'For a session today, start time must be later than the current time.')

        if start_time and duration:
            start_dt = datetime.combine(today, start_time)
            end_dt = start_dt + timedelta(hours=float(duration))
            if end_dt.date() > start_dt.date():
                self.add_error(
                    'duration_hours',
                    'Start time plus duration cannot go past midnight on the same day.',
                )

        return cleaned


class WorkshopProposalForm(forms.ModelForm):
    class Meta:
        model = WorkshopProposal
        fields = (
            'proposer_name',
            'proposer_email',
            'proposed_title',
            'preferred_date',
            'duration_hours',
            'expected_seats',
            'abstract',
        )
        widgets = {
            'preferred_date': forms.DateInput(attrs={'type': 'date'}),
            'duration_hours': forms.NumberInput(attrs={'step': '0.5', 'min': '0.5', 'max': '10.0'}),
            'expected_seats': forms.NumberInput(attrs={'min': '5', 'max': '300'}),
            'abstract': forms.Textarea(attrs={'rows': 4}),
        }

    def clean_proposed_title(self):
        title = self.cleaned_data['proposed_title'].strip()
        if len(title) < 5:
            raise forms.ValidationError('Proposal title must be at least 5 characters.')
        return title

    def clean_preferred_date(self):
        preferred_date = self.cleaned_data['preferred_date']
        if preferred_date < timezone.localdate():
            raise forms.ValidationError('Preferred workshop date must be today or in the future.')
        return preferred_date

    def clean_abstract(self):
        abstract = self.cleaned_data['abstract'].strip()
        if len(abstract) < 20:
            raise forms.ValidationError('Please provide an abstract of at least 20 characters.')
        return abstract
