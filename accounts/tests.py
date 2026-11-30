import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import UserProfile


def make_test_image(name='avatar.png', fmt='PNG', size=(64, 64)):
    buf = io.BytesIO()
    img = Image.new('RGB', size, color=(35, 80, 140))
    img.save(buf, format=fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=f'image/{fmt.lower()}')


class AccountsAuthTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_signup_with_valid_avatar_creates_profile(self):
        with override_settings(MEDIA_ROOT=self.media_dir):
            avatar = make_test_image('photo.png', 'PNG')
            resp = self.client.post(
                reverse('accounts:signup'),
                {
                    'username': 'maya_cs',
                    'first_name': 'Maya',
                    'last_name': 'Sen',
                    'email': 'maya.sen@cs.campus.edu',
                    'department': 'Computer Science',
                    'avatar': avatar,
                    'password1': 'StrongPass99!',
                    'password2': 'StrongPass99!',
                },
            )
            self.assertRedirects(resp, reverse('workshops:list'))
            user = User.objects.get(username='maya_cs')
            self.assertTrue(bool(user.profile.avatar))

    def test_signup_rejects_invalid_image_extension(self):
        with override_settings(MEDIA_ROOT=self.media_dir):
            gif_file = make_test_image('anim.gif', 'GIF')
            resp = self.client.post(
                reverse('accounts:signup'),
                {
                    'username': 'bad_avatar_user',
                    'first_name': 'Test',
                    'last_name': 'User',
                    'email': 'bad@cs.campus.edu',
                    'department': 'Computer Science',
                    'avatar': gif_file,
                    'password1': 'StrongPass99!',
                    'password2': 'StrongPass99!',
                },
            )
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(User.objects.filter(username='bad_avatar_user').exists())
            self.assertFormError(
                resp.context['form'],
                'avatar',
                'Unsupported image format. Please upload a JPG, PNG, or WEBP file.',
            )

            txt_file = SimpleUploadedFile('notes.txt', b'not an image', content_type='text/plain')
            resp_txt = self.client.post(
                reverse('accounts:signup'),
                {
                    'username': 'txt_avatar_user',
                    'first_name': 'Test',
                    'last_name': 'User',
                    'email': 'txt@cs.campus.edu',
                    'department': 'Computer Science',
                    'avatar': txt_file,
                    'password1': 'StrongPass99!',
                    'password2': 'StrongPass99!',
                },
            )
            self.assertEqual(resp_txt.status_code, 200)
            self.assertIn('avatar', resp_txt.context['form'].errors)

    def test_signup_rejects_oversized_image(self):
        with override_settings(MEDIA_ROOT=self.media_dir):
            oversized = SimpleUploadedFile(
                'big.png',
                b'x' * (2 * 1024 * 1024 + 50),
                content_type='image/png',
            )
            resp = self.client.post(
                reverse('accounts:signup'),
                {
                    'username': 'big_img_user',
                    'first_name': 'Big',
                    'last_name': 'File',
                    'email': 'big@cs.campus.edu',
                    'department': 'Computer Science',
                    'avatar': oversized,
                    'password1': 'StrongPass99!',
                    'password2': 'StrongPass99!',
                },
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIn('avatar', resp.context['form'].errors)

    def test_profile_photo_replacement_and_logout(self):
        with override_settings(MEDIA_ROOT=self.media_dir):
            user = User.objects.create_user(
                username='arjun',
                email='arjun@cs.campus.edu',
                password='Password123!',
                first_name='Arjun',
                last_name='K',
            )
            self.client.force_login(user)

            img1 = make_test_image('first.jpg', 'JPEG')
            resp = self.client.post(
                reverse('accounts:profile'),
                {
                    'first_name': 'Arjun',
                    'last_name': 'K',
                    'email': 'arjun@cs.campus.edu',
                    'department': 'AI & Data Science',
                    'avatar': img1,
                },
            )
            self.assertRedirects(resp, reverse('accounts:profile'))
            profile = UserProfile.objects.get(user=user)
            first_name = profile.avatar.name
            self.assertTrue(bool(first_name))

            img2 = make_test_image('second.webp', 'WEBP')
            self.client.post(
                reverse('accounts:profile'),
                {
                    'first_name': 'Arjun',
                    'last_name': 'K',
                    'email': 'arjun@cs.campus.edu',
                    'department': 'AI & Data Science',
                    'avatar': img2,
                },
            )
            profile.refresh_from_db()
            self.assertNotEqual(profile.avatar.name, first_name)

            logout_resp = self.client.post(reverse('accounts:logout'))
            self.assertRedirects(logout_resp, reverse('workshops:list'))
