from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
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


def staff_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/manage/login/?next={request.path}')
        if not (request.user.is_staff or request.user.is_superuser):
            raise PermissionDenied('Admin or coordinator access is required.')
        return view_func(request, *args, **kwargs)
    return _wrapped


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
    reserved_workshop_ids = set()
    if request.user.is_authenticated:
        reserved_workshop_ids = set(
            WorkshopRegistration.objects.filter(participant=request.user).values_list('workshop_id', flat=True)
        )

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
            'reserved_workshop_ids': reserved_workshop_ids,
        },
    )


@login_required
def my_workshops(request):
    workshops = Workshop.objects.filter(created_by=request.user).order_by('session_date', 'start_time')
    registrations = (
        WorkshopRegistration.objects.select_related('workshop')
        .filter(participant=request.user)
        .order_by('workshop__session_date')
    )
    return render(
        request,
        'workshops/my_workshops.html',
        {'workshops': workshops, 'registrations': registrations},
    )


def workshop_detail(request, pk):
    workshop = get_object_or_404(Workshop.objects.select_related('created_by'), pk=pk)
    user_registration = None
    if request.user.is_authenticated:
        user_registration = WorkshopRegistration.objects.filter(
            workshop=workshop,
            participant=request.user,
        ).first()

    return render(
        request,
        'workshops/workshop_detail.html',
        {
            'workshop': workshop,
            'can_manage': _can_manage_workshop(request.user, workshop),
            'is_registered': user_registration is not None,
            'user_registration': user_registration,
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
        next_url = request.POST.get('next')
        if next_url and next_url.startswith('/'):
            return redirect(next_url)
        return redirect('workshops:list')

    return render(request, 'workshops/workshop_confirm_delete.html', {'workshop': workshop})


@login_required
@require_POST
def toggle_registration(request, pk):
    next_url = request.POST.get('next')
    redirect_target = next_url if (next_url and next_url.startswith('/')) else None

    with transaction.atomic():
        workshop = get_object_or_404(Workshop.objects.select_for_update(), pk=pk)
        if workshop.schedule_status == 'past':
            messages.error(request, 'Registration is closed for completed sessions.')
            return redirect(redirect_target or 'workshops:detail', pk=pk) if not redirect_target else redirect(redirect_target)

        existing = WorkshopRegistration.objects.filter(
            workshop=workshop,
            participant=request.user,
        ).first()
        action = request.POST.get('action', 'reserve')

        if action == 'cancel':
            if existing:
                freed = existing.seats_reserved
                existing.delete()
                workshop.registered_seats = max(workshop.registered_seats - freed, 0)
                workshop.save(update_fields=['registered_seats'])
                messages.info(request, f'Cancelled your reservation ({freed} seat{"s" if freed != 1 else ""}).')
        else:
            raw_seats = request.POST.get('seats_count', '1')
            try:
                seats_to_book = int(raw_seats)
            except (ValueError, TypeError):
                seats_to_book = 0

            if seats_to_book < 1:
                messages.error(request, 'Please select at least 1 seat to reserve.')
            elif workshop.is_full:
                messages.error(request, 'No seats remaining for this workshop.')
            elif seats_to_book > workshop.seats_remaining:
                messages.error(
                    request,
                    f'Only {workshop.seats_remaining} seat{"s" if workshop.seats_remaining != 1 else ""} available.',
                )
            else:
                if existing:
                    existing.seats_reserved += seats_to_book
                    existing.save(update_fields=['seats_reserved'])
                else:
                    WorkshopRegistration.objects.create(
                        workshop=workshop,
                        participant=request.user,
                        seats_reserved=seats_to_book,
                    )
                workshop.registered_seats += seats_to_book
                workshop.save(update_fields=['registered_seats'])
                messages.success(
                    request,
                    f'Reserved {seats_to_book} seat{"s" if seats_to_book != 1 else ""} for "{workshop.title}".',
                )

    if redirect_target:
        return redirect(redirect_target)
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


def admin_login_view(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect('workshops:admin_dashboard')

    error_msg = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is None:
            error_msg = 'Invalid admin username or password.'
        elif not (user.is_staff or user.is_superuser):
            error_msg = 'This account does not have Admin/Coordinator privileges.'
        else:
            login(request, user)
            messages.success(request, f'Signed in to Admin Console as {user.username}.')
            next_url = request.GET.get('next') or request.POST.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('workshops:admin_dashboard')

    return render(request, 'workshops/admin_login.html', {'error_msg': error_msg})


@staff_required
def admin_dashboard(request):
    today = timezone.localdate()
    workshops = Workshop.objects.select_related('created_by').all()
    proposals = WorkshopProposal.objects.select_related('submitted_by').all()
    users = User.objects.select_related('profile').order_by('-is_superuser', '-is_staff', 'username')

    stats = {
        'total_workshops': workshops.count(),
        'upcoming_workshops': workshops.filter(session_date__gte=today).count(),
        'pending_proposals': proposals.filter(status='pending').count(),
        'total_users': users.count(),
    }

    return render(
        request,
        'workshops/admin_dashboard.html',
        {
            'workshops': workshops,
            'proposals': proposals,
            'users': users,
            'stats': stats,
        },
    )


@staff_required
@require_POST
def admin_proposal_action(request, pk):
    proposal = get_object_or_404(WorkshopProposal, pk=pk)
    action = request.POST.get('action')
    if action == 'approve':
        proposal.status = 'approved'
        proposal.save(update_fields=['status'])
        messages.success(request, f'Approved proposal "{proposal.proposed_title}".')
    elif action == 'schedule':
        proposal.status = 'scheduled'
        proposal.save(update_fields=['status'])
        messages.success(request, f'Marked "{proposal.proposed_title}" as Scheduled.')
    elif action == 'delete':
        title = proposal.proposed_title
        proposal.delete()
        messages.success(request, f'Deleted proposal "{title}".')
    return redirect('workshops:admin_dashboard')


@staff_required
@require_POST
def admin_user_action(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    action = request.POST.get('action')

    if target_user == request.user:
        messages.error(request, 'You cannot modify or delete your own active admin account here.')
        return redirect('workshops:admin_dashboard')

    if target_user.is_superuser:
        messages.error(request, 'Superuser accounts cannot be modified or deleted from this panel.')
        return redirect('workshops:admin_dashboard')

    if action == 'toggle_staff':
        target_user.is_staff = not target_user.is_staff
        target_user.save(update_fields=['is_staff'])
        role_label = 'Staff Coordinator' if target_user.is_staff else 'Participant'
        messages.success(request, f'Updated {target_user.username} role to {role_label}.')
    elif action == 'delete':
        uname = target_user.username
        target_user.delete()
        messages.success(request, f'Removed user account "{uname}".')

    return redirect('workshops:admin_dashboard')
