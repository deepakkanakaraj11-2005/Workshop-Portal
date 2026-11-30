from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from workshops.models import Workshop, WorkshopProposal


class Command(BaseCommand):
    help = 'Populate sample workshops and proposals for local testing and demo.'

    def handle(self, *args, **options):
        admin_user, a_created = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Department',
                'last_name': 'Admin',
                'email': 'admin@cs.campus.edu',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if a_created:
            admin_user.set_password('AdminPass123!')
            admin_user.save()

        coord, created = User.objects.get_or_create(
            username='coordinator',
            defaults={
                'first_name': 'Rohan',
                'last_name': 'Menon',
                'email': 'rohan.menon@cs.campus.edu',
                'is_staff': True,
            },
        )
        if created:
            coord.set_password('PortalPass123!')
            coord.save()
        elif not coord.is_staff:
            coord.is_staff = True
            coord.save(update_fields=['is_staff'])

        speaker_user, s_created = User.objects.get_or_create(
            username='ananya',
            defaults={
                'first_name': 'Ananya',
                'last_name': 'Rao',
                'email': 'ananya.rao@cs.campus.edu',
            },
        )
        if s_created:
            speaker_user.set_password('PortalPass123!')
            speaker_user.save()

        today = timezone.localdate()
        sample_workshops = [
            ('Docker & Container Workflows Lab', 'workshop', 'Dr. Vivek Nair', 'vivek.nair@cs.campus.edu', 2, time(10, 0), Decimal('2.5'), 'Block B, Lab 204', 40, 18, 'Hands-on session covering multi-stage Dockerfiles, compose networks, and volume mounts for Django apps.'),
            ('Graph Neural Networks Reading Group', 'colloquium', 'Ananya Rao', 'ananya.rao@cs.campus.edu', 5, time(14, 30), Decimal('1.5'), 'CS Seminar Hall', 35, 12, 'Walkthrough of message-passing architectures and practical node classification benchmarks in PyTorch Geometric.'),
            ('Applied PostgreSQL Query Tuning', 'workshop', 'Karthik Iyer', 'karthik.iyer@alumni.campus.edu', 8, time(11, 0), Decimal('2.0'), 'Systems Lab 102', 30, 24, 'Interpreting EXPLAIN ANALYZE plans, composite indexes, and avoiding N+1 queries in ORM-backed web applications.'),
            ('Git Branching & Code Review Clinic', 'workshop', 'Rohan Menon', 'rohan.menon@cs.campus.edu', 1, time(18, 30), Decimal('1.5'), 'Block A, Room 301', 45, 21, 'Practical exercises on rebasing, resolving merge conflicts cleanly, and structuring pull requests.'),
            ('REST API Authentication & OWASP Checklist', 'seminar', 'Meera Krishnan', 'meera.k@sec-lab.org', 11, time(15, 0), Decimal('2.0'), 'Auditorium Annex', 80, 34, 'Overview of session cookies, CSRF protection, token rotation, and common injection flaws in web backends.'),
            ('Linux Shell Scripting & Automation', 'workshop', 'Suresh Babu', 'suresh.b@cs.campus.edu', 14, time(9, 30), Decimal('3.0'), 'Block B, Lab 201', 40, 9, 'Writing maintainable bash scripts with awk, sed, cron jobs, and exit-code handling for lab servers.'),
            ('Distributed Consensus: Raft in Practice', 'colloquium', 'Prof. Arvind Kulkarni', 'arvind.k@cs.campus.edu', 18, time(16, 0), Decimal('1.5'), 'CS Seminar Hall', 50, 27, 'Leader election, log replication, and failure recovery scenarios walked through with interactive state diagrams.'),
            ('Automated Testing with Pytest & Django', 'workshop', 'Neha Sharma', 'neha.sharma@cs.campus.edu', 21, time(10, 30), Decimal('2.0'), 'Block B, Lab 204', 35, 14, 'Structuring fixtures, testing form validation edge cases, and running CI checks before deployment.'),
            ('Compiler Frontends with ANTLR', 'seminar', 'Dr. Thomas Mathew', 'thomas.m@cs.campus.edu', 25, time(14, 0), Decimal('2.0'), 'CS Seminar Hall', 45, 19, 'Building lexers, parse trees, and custom visitors for small domain-specific languages.'),
            ('Deploying Python Web Apps on Cloud VMs', 'workshop', 'Rohan Menon', 'rohan.menon@cs.campus.edu', 29, time(11, 0), Decimal('2.5'), 'Systems Lab 102', 40, 16, 'Configuring Gunicorn, WhiteNoise static assets, environment variables, and reverse proxies.'),
            ('Time-Series Forecasting Pitfalls', 'colloquium', 'Priya Deshmukh', 'priya.d@cs.campus.edu', 32, time(15, 0), Decimal('1.5'), 'CS Seminar Hall', 40, 32, 'Evaluating walk-forward validation, data leakage, and baseline seasonal naive models.'),
            ('Academic LaTeX & Beamer Templates', 'workshop', 'Ananya Rao', 'ananya.rao@cs.campus.edu', 35, time(10, 0), Decimal('2.0'), 'Block A, Room 301', 30, 28, 'Formatting thesis chapters, BibTeX citations, and clean seminar slide decks.'),
        ]

        created_count = 0
        for item in sample_workshops:
            title, cat, speaker, email, day_offset, s_time, dur, venue, limit, reg, desc = item
            ws, was_created = Workshop.objects.get_or_create(
                title=title,
                defaults={
                    'category': cat,
                    'speaker_name': speaker,
                    'speaker_email': email,
                    'session_date': today + timedelta(days=day_offset),
                    'start_time': s_time,
                    'duration_hours': dur,
                    'venue': venue,
                    'seat_limit': limit,
                    'registered_seats': reg,
                    'description': desc,
                    'created_by': coord if created_count % 2 == 0 else speaker_user,
                },
            )
            if was_created:
                created_count += 1
            elif ws.session_date < today:
                ws.session_date = today + timedelta(days=day_offset)
                ws.save(update_fields=['session_date'])

        proposals = [
            ('Siddharth Verma', 'siddharth.v@cs.campus.edu', 'Intro to Vector Search with pgvector', today + timedelta(days=16), Decimal('1.5'), 35, 'Practical workshop comparing HNSW and IVFFlat indexes inside PostgreSQL for semantic document retrieval.', 'pending'),
            ('Deepika Nair', 'deepika.n@cs.campus.edu', 'Profiling Python Memory Leaks', today + timedelta(days=23), Decimal('2.0'), 25, 'Using tracemalloc, objgraph, and cProfile to diagnose slow endpoints and high memory usage in data pipelines.', 'approved'),
        ]
        for p_name, p_email, p_title, p_date, p_dur, p_seats, p_abs, p_status in proposals:
            WorkshopProposal.objects.get_or_create(
                proposed_title=p_title,
                defaults={
                    'proposer_name': p_name,
                    'proposer_email': p_email,
                    'preferred_date': p_date,
                    'duration_hours': p_dur,
                    'expected_seats': p_seats,
                    'abstract': p_abs,
                    'status': p_status,
                },
            )

        self.stdout.write(self.style.SUCCESS(f'Seed complete ({created_count} new workshops added).'))
