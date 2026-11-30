from django.contrib import admin

from .models import Workshop, WorkshopProposal, WorkshopRegistration


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'speaker_name', 'session_date', 'venue', 'registered_seats', 'seat_limit')
    list_filter = ('category', 'session_date')
    search_fields = ('title', 'speaker_name', 'venue')


@admin.register(WorkshopRegistration)
class WorkshopRegistrationAdmin(admin.ModelAdmin):
    list_display = ('workshop', 'participant', 'registered_at')


@admin.register(WorkshopProposal)
class WorkshopProposalAdmin(admin.ModelAdmin):
    list_display = ('proposed_title', 'proposer_name', 'preferred_date', 'expected_seats', 'status')
    list_filter = ('status',)
