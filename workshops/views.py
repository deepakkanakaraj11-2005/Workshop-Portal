from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import WorkshopForm, WorkshopProposalForm
from .models import Workshop, WorkshopProposal, WorkshopRegistration


def _can_manage_workshop(user, workshop):
    return user.is_authenticated and (workshop.created_by_id == user.id or user.is_staff)


def workshop_list(request):
    today = timezone.localdate()
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    schedule = request.GET.get('schedule', 'all').strip()

    workshops_qs = Workshop.objects.select_related('created_by').all()
    if query:
        workshops_qs = workshops_qs.filter(
            Q(title__icontains=query)
            | Q(speaker_name__icontains=query)
            | Q(venue__icontains=query)
            | Q(description__icontains=query)
        )
    if category in dict(Workshop.CATEGORY_CHOICES):
        workshops_qs = workshops_qs.filter(category=category)
    if schedule == 'upcoming':
        workshops_qs = workshops_qs.filter(session_date__gte=today)
    elif schedule == 'past':
        workshops_qs = workshops_qs.filter(session_date__lt=today)

    paginator = Paginator(workshops_qs, 5)
    raw_page = request.GET.get('page', '1')
    page_notice = None

    try:
        page_num = int(raw_page)
        if page_num < 1:
            page_notice = 'Page number cannot be less than 1. Showing page 1.'
            page_obj = paginator.page(1)
        else:
            page_obj = paginator.page(page_num)
    except (ValueError, TypeError, PageNotAnInteger):
        if raw_page != '1':
            page_notice = f'Invalid page "{raw_page}". Showing page 1 instead.'
        page_obj = paginator.page(1)
    except EmptyPage:
        last_page = paginator.num_pages
        page_notice = f'Requested page {raw_page} is out of range. Showing page {last_page}.'
        page_obj = paginator.page(last_page)

    upcoming_count = Workshop.objects.filter(session_date__gte=today).count()
    total_count = Workshop.objects.count()

    return render(
        request,
        'workshops/workshop_list.html',
        {
            'page_obj': page_obj,
            'workshops': page_obj.object_list,
            'query': query,
            'selected_category': category,
            'selected_schedule': schedule,
            'category_choices': Workshop.CATEGORY_CHOICES,
            'page_notice': page_notice,
            'upcoming_count': upcoming_count,
            'total_count': total_count,
        },
    )


def workshop_detail(request, pk):
    workshop = get_object_or_404(Workshop.objects.select_related('created_by'), pk=pk)
    is_registered = False
    if request.user.is_authenticated:
        is_registered = WorkshopRegistration.objects.filter(
            workshop=workshop,
            participant=request.user,
        ).exists()

    return render(
        request,
        'workshops/workshop_detail.html',
        {
            'workshop': workshop,
            'can_manage': _can_manage_workshop(request.user, workshop),
            'is_registered': is_registered,
        },
    )


@login_required
def workshop_create(request):
    if request.method == 'POST':
        form = WorkshopForm(request.POST)
        if form.is_valid():
            workshop = form.save(commit=False)
            workshop.created_by = request.user
            workshop.save()
            messages.success(request, f'Workshop "{workshop.title}" has been published.')
            return redirect('workshops:detail', pk=workshop.pk)
    else:
        form = WorkshopForm()

    return render(
        request,
        'workshops/workshop_form.html',
        {'form': form, 'is_edit': False},
    )


@login_required
def workshop_update(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    if not _can_manage_workshop(request.user, workshop):
        raise PermissionDenied('Only the workshop coordinator or staff can edit this session.')

    if request.method == 'POST':
        form = WorkshopForm(request.POST, instance=workshop)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated "{workshop.title}".')
            return redirect('workshops:detail', pk=workshop.pk)
    else:
        form = WorkshopForm(instance=workshop)

    return render(
        request,
        'workshops/workshop_form.html',
        {'form': form, 'workshop': workshop, 'is_edit': True},
    )


@login_required
def workshop_delete(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    if not _can_manage_workshop(request.user, workshop):
        raise PermissionDenied('Only the workshop coordinator or staff can delete this session.')

    if request.method == 'POST':
        title = workshop.title
        workshop.delete()
        messages.success(request, f'Workshop "{title}" was deleted.')
        return redirect('workshops:list')

    return render(request, 'workshops/workshop_confirm_delete.html', {'workshop': workshop})


@login_required
@require_POST
def toggle_registration(request, pk):
    with transaction.atomic():
        workshop = get_object_or_404(Workshop.objects.select_for_update(), pk=pk)
        if workshop.schedule_status == 'past':
            messages.error(request, 'Registration is closed for completed sessions.')
            return redirect('workshops:detail', pk=pk)

        existing = WorkshopRegistration.objects.filter(
            workshop=workshop,
            participant=request.user,
        ).first()
        if existing:
            existing.delete()
            workshop.registered_seats = max(workshop.registered_seats - 1, 0)
            workshop.save(update_fields=['registered_seats'])
            messages.info(request, 'Your seat reservation has been cancelled.')
        else:
            if workshop.is_full:
                messages.error(request, 'No seats remaining for this workshop.')
            else:
                WorkshopRegistration.objects.create(workshop=workshop, participant=request.user)
                workshop.registered_seats += 1
                workshop.save(update_fields=['registered_seats'])
                messages.success(request, 'Seat reserved! See you at the session.')

    return redirect('workshops:detail', pk=pk)


def proposal_submit(request):
    initial = {}
    if request.user.is_authenticated:
        full_name = request.user.get_full_name() or request.user.username
        initial = {'proposer_name': full_name, 'proposer_email': request.user.email}

    if request.method == 'POST':
        form = WorkshopProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            if request.user.is_authenticated:
                proposal.submitted_by = request.user
            proposal.save()
            messages.success(
                request,
                'Your workshop proposal has been recorded for department review.',
            )
            return redirect('workshops:proposals')
    else:
        form = WorkshopProposalForm(initial=initial)

    return render(request, 'workshops/proposal_form.html', {'form': form})


def proposal_list(request):
    proposals_qs = WorkshopProposal.objects.select_related('submitted_by').all()
    paginator = Paginator(proposals_qs, 5)
    page_obj = paginator.get_page(request.GET.get('page', 1))
    return render(
        request,
        'workshops/proposal_list.html',
        {'page_obj': page_obj, 'proposals': page_obj.object_list},
    )
