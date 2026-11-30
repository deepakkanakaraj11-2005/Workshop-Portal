from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Workshop, WorkshopProposal


class WorkshopPortalTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='coord1',
            email='coord1@cs.campus.edu',
            password='Password123!',
        )
        self.other = User.objects.create_user(
            username='student2',
            email='student2@cs.campus.edu',
            password='Password123!',
        )
        self.future_date = timezone.localdate() + timedelta(days=7)

    def _create_workshop(self, idx=1, owner=None):
        return Workshop.objects.create(
            title=f'Workshop Session {idx}',
            category='workshop',
            speaker_name='Dr. Speaker',
            speaker_email='speaker@cs.campus.edu',
            session_date=self.future_date + timedelta(days=idx),
            start_time=time(10, 0),
            duration_hours=Decimal('2.0'),
            venue='Lab 204',
            seat_limit=30,
            description='Detailed workshop description covering lab exercises.',
            created_by=owner or self.owner,
        )

    def test_workshop_crud_workflow_and_ownership(self):
        self.client.force_login(self.owner)
        create_resp = self.client.post(
            reverse('workshops:create'),
            {
                'title': 'Django ORM Deep Dive',
                'category': 'workshop',
                'speaker_name': 'Prof. Menon',
                'speaker_email': 'menon@cs.campus.edu',
                'session_date': self.future_date.isoformat(),
                'start_time': '14:00',
                'duration_hours': '2.0',
                'venue': 'CS Seminar Hall',
                'seat_limit': 40,
                'description': 'Learn select_related, prefetch_related, and transactions in Django ORM.',
            },
        )
        ws = Workshop.objects.get(title='Django ORM Deep Dive')
        self.assertRedirects(create_resp, reverse('workshops:detail', args=[ws.pk]))

        # Non-owner cannot edit or delete
        self.client.force_login(self.other)
        forbidden_edit = self.client.post(reverse('workshops:update', args=[ws.pk]), {'title': 'Hack'})
        self.assertEqual(forbidden_edit.status_code, 403)
        forbidden_del = self.client.post(reverse('workshops:delete', args=[ws.pk]))
        self.assertEqual(forbidden_del.status_code, 403)

        # Owner can update and delete
        self.client.force_login(self.owner)
        update_resp = self.client.post(
            reverse('workshops:update', args=[ws.pk]),
            {
                'title': 'Django ORM & Query Optimization',
                'category': 'workshop',
                'speaker_name': 'Prof. Menon',
                'speaker_email': 'menon@cs.campus.edu',
                'session_date': self.future_date.isoformat(),
                'start_time': '14:00',
                'duration_hours': '2.5',
                'venue': 'CS Seminar Hall',
                'seat_limit': 45,
                'description': 'Learn select_related, prefetch_related, and transactions in Django ORM.',
            },
        )
        self.assertRedirects(update_resp, reverse('workshops:detail', args=[ws.pk]))
        ws.refresh_from_db()
        self.assertEqual(ws.title, 'Django ORM & Query Optimization')
        self.assertEqual(ws.seat_limit, 45)

        del_resp = self.client.post(reverse('workshops:delete', args=[ws.pk]))
        self.assertRedirects(del_resp, reverse('workshops:list'))
        self.assertFalse(Workshop.objects.filter(pk=ws.pk).exists())

    def test_workshop_validation_rejects_past_date_bad_seats_and_midnight_spill(self):
        self.client.force_login(self.owner)
        past_date = (timezone.localdate() - timedelta(days=3)).isoformat()
        resp = self.client.post(
            reverse('workshops:create'),
            {
                'title': 'Invalid Session',
                'category': 'seminar',
                'speaker_name': 'Test Speaker',
                'speaker_email': 'not-an-email',
                'session_date': past_date,
                'start_time': '23:00',
                'duration_hours': '2.0',
                'venue': 'Hall A',
                'seat_limit': 0,
                'description': 'Valid length description for testing form rules.',
            },
        )
        self.assertEqual(resp.status_code, 200)
        form = resp.context['form']
        self.assertIn('speaker_email', form.errors)
        self.assertIn('session_date', form.errors)
        self.assertIn('duration_hours', form.errors)
        self.assertIn('seat_limit', form.errors)

    def test_pagination_and_out_of_range_pages(self):
        for i in range(1, 8):
            self._create_workshop(idx=i)

        resp_p1 = self.client.get(reverse('workshops:list'))
        self.assertEqual(resp_p1.status_code, 200)
        self.assertEqual(len(resp_p1.context['workshops']), 5)

        resp_p2 = self.client.get(reverse('workshops:list') + '?page=2')
        self.assertEqual(len(resp_p2.context['workshops']), 2)

        resp_invalid = self.client.get(reverse('workshops:list') + '?page=abc')
        self.assertEqual(resp_invalid.context['page_obj'].number, 1)
        self.assertIsNotNone(resp_invalid.context['page_notice'])

        resp_oob = self.client.get(reverse('workshops:list') + '?page=999')
        self.assertEqual(resp_oob.context['page_obj'].number, 2)
        self.assertIsNotNone(resp_oob.context['page_notice'])

    def test_proposal_submission_validation_and_creation(self):
        resp = self.client.post(
            reverse('workshops:proposal_submit'),
            {
                'proposer_name': 'Kiran Rao',
                'proposer_email': 'kiran@cs.campus.edu',
                'proposed_title': 'Intro to WebAssembly',
                'preferred_date': self.future_date.isoformat(),
                'duration_hours': '1.5',
                'expected_seats': 30,
                'abstract': 'Hands-on overview of compiling Rust functions to WebAssembly modules.',
            },
        )
        self.assertRedirects(resp, reverse('workshops:proposals'))
        self.assertTrue(WorkshopProposal.objects.filter(proposed_title='Intro to WebAssembly').exists())

    def test_admin_login_and_dashboard_actions(self):
        admin_user = User.objects.create_superuser(
            username='portal_admin',
            email='admin@cs.campus.edu',
            password='AdminPassword123!',
            first_name='Department',
            last_name='Admin',
        )
        self.assertEqual(admin_user.profile.initials, 'DA')

        # Non-staff user is rejected on admin login
        bad_login = self.client.post(
            reverse('workshops:admin_login'),
            {'username': 'student2', 'password': 'Password123!'},
        )
        self.assertEqual(bad_login.status_code, 200)
        self.assertContains(bad_login, 'Admin/Coordinator privileges')

        # Staff/superuser can log in and manage proposals, workshops, and users
        ok_login = self.client.post(
            reverse('workshops:admin_login'),
            {'username': 'portal_admin', 'password': 'AdminPassword123!'},
        )
        self.assertRedirects(ok_login, reverse('workshops:admin_dashboard'))

        prop = WorkshopProposal.objects.create(
            proposer_name='Test Proposer',
            proposer_email='prop@cs.campus.edu',
            proposed_title='Rust Async Primer',
            preferred_date=self.future_date,
            duration_hours=Decimal('1.5'),
            expected_seats=25,
            abstract='Introduction to Tokio tasks and async streams in Rust.',
        )
        self.client.post(
            reverse('workshops:admin_proposal_action', args=[prop.pk]),
            {'action': 'approve'},
        )
        prop.refresh_from_db()
        self.assertEqual(prop.status, 'approved')

        self.client.post(
            reverse('workshops:admin_user_action', args=[self.other.pk]),
            {'action': 'toggle_staff'},
        )
        self.other.refresh_from_db()
        self.assertTrue(self.other.is_staff)

        ws = self._create_workshop(idx=9, owner=self.owner)
        # Admin can edit and delete another user's workshop
        self.assertEqual(self.client.get(reverse('workshops:update', args=[ws.pk])).status_code, 200)
        del_resp = self.client.post(
            reverse('workshops:delete', args=[ws.pk]),
            {'next': reverse('workshops:admin_dashboard')},
        )
        self.assertRedirects(del_resp, reverse('workshops:admin_dashboard'))
        self.assertFalse(Workshop.objects.filter(pk=ws.pk).exists())

    def test_reserve_all_available_seats_and_cancel(self):
        ws = Workshop.objects.create(
            title='Seat Capacity Booking Test',
            category='workshop',
            speaker_name='Dr. Test',
            speaker_email='test@cs.campus.edu',
            session_date=self.future_date,
            start_time=time(10, 0),
            duration_hours=Decimal('2.0'),
            venue='Lab 101',
            seat_limit=5,
            registered_seats=2,
            description='Testing multi-seat reservation up to total capacity.',
            created_by=self.owner,
        )
        self.client.force_login(self.other)

        # Cannot exceed remaining 3 seats
        over = self.client.post(
            reverse('workshops:toggle_registration', args=[ws.pk]),
            {'action': 'reserve', 'seats_count': 4},
        )
        self.assertRedirects(over, reverse('workshops:detail', args=[ws.pk]))
        ws.refresh_from_db()
        self.assertEqual(ws.registered_seats, 2)

        # Book all 3 remaining seats
        ok = self.client.post(
            reverse('workshops:toggle_registration', args=[ws.pk]),
            {'action': 'reserve', 'seats_count': 3},
        )
        self.assertRedirects(ok, reverse('workshops:detail', args=[ws.pk]))
        ws.refresh_from_db()
        self.assertEqual(ws.registered_seats, 5)
        self.assertTrue(ws.is_full)

        # Cancel frees all 3 reserved seats back
        cancel = self.client.post(
            reverse('workshops:toggle_registration', args=[ws.pk]),
            {'action': 'cancel'},
        )
        self.assertRedirects(cancel, reverse('workshops:detail', args=[ws.pk]))
        ws.refresh_from_db()
        self.assertEqual(ws.registered_seats, 2)
        self.assertFalse(ws.is_full)
