from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Workshop(models.Model):
    CATEGORY_CHOICES = [
        ('workshop', 'Hands-on Workshop'),
        ('colloquium', 'Research Colloquium'),
        ('seminar', 'Seminar Series'),
    ]

    title = models.CharField(max_length=160)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='workshop')
    speaker_name = models.CharField(max_length=120)
    speaker_email = models.EmailField()
    session_date = models.DateField()
    start_time = models.TimeField()
    duration_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=Decimal('2.0'),
        validators=[MinValueValidator(Decimal('0.5')), MaxValueValidator(Decimal('12.0'))],
    )
    venue = models.CharField(max_length=120)
    seat_limit = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(500)]
    )
    registered_seats = models.PositiveIntegerField(default=0)
    description = models.TextField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='workshops',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['session_date', 'start_time']

    def __str__(self):
        return f'{self.title} ({self.session_date})'

    def clean(self):
        super().clean()
        if self.seat_limit is not None and self.registered_seats > self.seat_limit:
            raise ValidationError(
                {'seat_limit': 'Seat limit cannot be less than currently registered seats.'}
            )
        if self.start_time and self.duration_hours:
            start_dt = datetime.combine(timezone.localdate(), self.start_time)
            end_dt = start_dt + timedelta(hours=float(self.duration_hours))
            if end_dt.date() > start_dt.date():
                raise ValidationError(
                    {'duration_hours': 'Session duration cannot extend past midnight.'}
                )

    @property
    def end_time(self):
        start_dt = datetime.combine(self.session_date, self.start_time)
        return (start_dt + timedelta(hours=float(self.duration_hours))).time()

    @property
    def seats_remaining(self):
        return max(self.seat_limit - self.registered_seats, 0)

    @property
    def is_full(self):
        return self.registered_seats >= self.seat_limit

    @property
    def schedule_status(self):
        today = timezone.localdate()
        if self.session_date < today:
            return 'past'
        if self.session_date == today:
            return 'today'
        return 'upcoming'


class WorkshopRegistration(models.Model):
    workshop = models.ForeignKey(
        Workshop,
        on_delete=models.CASCADE,
        related_name='registrations',
    )
    participant = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='workshop_registrations',
    )
    seats_reserved = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('workshop', 'participant')
        ordering = ['-registered_at']

    def __str__(self):
        return f'{self.participant.username} -> {self.workshop.title}'


class WorkshopProposal(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('scheduled', 'Scheduled'),
    ]

    proposer_name = models.CharField(max_length=120)
    proposer_email = models.EmailField()
    proposed_title = models.CharField(max_length=160)
    preferred_date = models.DateField()
    duration_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=Decimal('1.5'),
        validators=[MinValueValidator(Decimal('0.5')), MaxValueValidator(Decimal('10.0'))],
    )
    expected_seats = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(5), MaxValueValidator(300)],
    )
    abstract = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proposals',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.proposed_title} by {self.proposer_name}'
