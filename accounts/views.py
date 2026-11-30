from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ProfileUpdateForm, SignupForm, UserUpdateForm
from .models import UserProfile


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('workshops:list')

    if request.method == 'POST':
        form = SignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created. Welcome to the CS Workshop Portal.')
            return redirect('workshops:list')
    else:
        form = SignupForm()

    return render(request, 'accounts/signup.html', {'form': form})


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    old_avatar_name = profile.avatar.name if profile.avatar else None

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            updated_profile = profile_form.save(commit=False)
            new_upload = 'avatar' in request.FILES

            if profile_form.cleaned_data.get('clear_avatar') and not new_upload:
                if updated_profile.avatar:
                    updated_profile.avatar.delete(save=False)
                updated_profile.avatar = None
            elif new_upload and old_avatar_name and old_avatar_name != updated_profile.avatar.name:
                # Remove superseded file so media/avatars doesn't accumulate stale uploads
                storage = updated_profile.avatar.storage
                if storage.exists(old_avatar_name):
                    storage.delete(old_avatar_name)

            updated_profile.save()
            messages.success(request, 'Your profile details and photo were updated.')
            return redirect('accounts:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile)

    return render(
        request,
        'accounts/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'profile': profile,
        },
    )
