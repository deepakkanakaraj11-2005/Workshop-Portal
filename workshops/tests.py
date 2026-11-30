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
