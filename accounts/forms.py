from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile
from .validators import validate_profile_image


class SignupForm(UserCreationForm):
    first_name = forms.CharField(max_length=60, required=True)
    last_name = forms.CharField(max_length=60, required=True)
    email = forms.EmailField(required=True)
    department = forms.CharField(max_length=100, initial='Computer Science', required=True)
    avatar = forms.ImageField(
        required=False,
        validators=[validate_profile_image],
        help_text='Optional. JPG, PNG, or WEBP up to 2 MB.',
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'department', 'avatar', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.department = self.cleaned_data['department'].strip()
            avatar = self.cleaned_data.get('avatar')
            if avatar:
                profile.avatar = avatar
            profile.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'autofocus': True, 'placeholder': 'Enter username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter password'})
    )


class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Another account is already using this email address.')
        return email


class ProfileUpdateForm(forms.ModelForm):
    clear_avatar = forms.BooleanField(required=False, label='Remove current photo')

    class Meta:
        model = UserProfile
        fields = ('department', 'avatar')
        widgets = {
            'avatar': forms.FileInput(attrs={'accept': '.jpg,.jpeg,.png,.webp'}),
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and hasattr(avatar, 'size'):
            validate_profile_image(avatar)
        return avatar
