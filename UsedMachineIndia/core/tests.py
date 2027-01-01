from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from machinery.models import Machinery, MachineryCategory

from .models import ContactMessage

User = get_user_model()


class CorePagesPhase9Tests(TestCase):
    def test_public_core_pages_load(self):
        for route in ('home', 'about', 'how_it_works', 'seller_info', 'contact'):
            resp = self.client.get(reverse(route))
            self.assertEqual(resp.status_code, 200)

    def test_browse_machinery_links_point_to_machinery_list(self):
        machinery_url = reverse('machinery_list')
        for route in ('home', 'about', 'how_it_works'):
            resp = self.client.get(reverse(route))
            self.assertContains(resp, f'href="{machinery_url}"')

    def test_contact_form_valid_and_invalid_submission(self):
        contact_url = reverse('contact')

        bad_resp = self.client.post(contact_url, {'name': '', 'email': '', 'message': ''})
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'Please fill in your name, email address, and message.')
        self.assertEqual(ContactMessage.objects.count(), 0)

        good_resp = self.client.post(
            contact_url,
            {
                'name': 'Rajesh Patel',
                'email': 'rajesh@example.com',
                'phone': '+919876543210',
                'subject': 'buy',
                'message': 'Looking for CNC lathe options in Gujarat.',
            },
            follow=True,
        )
        self.assertRedirects(good_resp, contact_url)
        self.assertContains(good_resp, 'Thank you, Rajesh Patel!')
        self.assertEqual(ContactMessage.objects.count(), 1)
        saved = ContactMessage.objects.first()
        self.assertEqual(saved.email, 'rajesh@example.com')

    def test_load_sample_data_command_is_idempotent_and_populates_home(self):
        call_command('load_sample_data')
        call_command('load_sample_data')

        self.assertEqual(MachineryCategory.objects.count(), 6)
        self.assertEqual(Machinery.objects.filter(status='approved').count(), 6)

        home_resp = self.client.get(reverse('home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'Ace Micromatic VMC850 Machining Center')

    def test_recently_viewed_and_similar_machinery(self):
        call_command('load_sample_data')
        buyer = User.objects.create_user(
            username='rv_buyer',
            email='rv_buyer@example.com',
            password='StrongPass@2026!',
            role='buyer',
        )
        self.client.login(username='rv_buyer', password='StrongPass@2026!')

        cnc_machines = list(
            Machinery.objects.filter(
                status='approved',
                category__name='CNC & Turning Machines',
            )
        )
        self.assertGreaterEqual(len(cnc_machines), 2)
        target_machine = cnc_machines[0]
        other_cnc = cnc_machines[1]

        detail_resp = self.client.get(reverse('machinery_detail', args=[target_machine.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Similar Machinery in CNC &amp; Turning Machines')
        self.assertContains(detail_resp, other_cnc.title)

        dash_resp = self.client.get(reverse('buyer_dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertEqual([m.pk for m in dash_resp.context['recently_viewed']], [target_machine.pk])
        self.assertContains(dash_resp, target_machine.title)
