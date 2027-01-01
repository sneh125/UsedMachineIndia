from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from machinery.models import Machinery, MachineryCategory
from sellers.models import SellerProfile

from .models import Enquiry

User = get_user_model()


class EnquiryPhase7Tests(TestCase):
    def setUp(self):
        self.password = 'StrongPass@2026!'
        self.buyer = User.objects.create_user(
            username='enq_buyer',
            email='enq_buyer@example.com',
            first_name='Rohan',
            last_name='Mehta',
            phone_number='+919825011111',
            password=self.password,
            role='buyer',
        )
        self.other_buyer = User.objects.create_user(
            username='enq_other_buyer',
            email='enq_other_buyer@example.com',
            first_name='Karan',
            last_name='Shah',
            phone_number='+919825022222',
            password=self.password,
            role='buyer',
        )
        self.seller = User.objects.create_user(
            username='enq_seller',
            email='enq_seller@example.com',
            first_name='Suresh',
            last_name='Patel',
            phone_number='+919825033333',
            password=self.password,
            role='seller',
        )
        SellerProfile.objects.create(
            user=self.seller,
            business_name='Patel CNC Solutions',
            business_address='GIDC Vatva',
            city='Ahmedabad',
            state='Gujarat',
        )
        self.other_seller = User.objects.create_user(
            username='enq_other_seller',
            email='enq_other_seller@example.com',
            password=self.password,
            role='seller',
        )
        self.admin = User.objects.create_superuser(
            username='enq_admin',
            email='enq_admin@example.com',
            password=self.password,
        )

        self.category = MachineryCategory.objects.create(name='CNC Machines', is_active=True)
        self.approved_machine = Machinery.objects.create(
            seller=self.seller,
            category=self.category,
            title='LMW CNC Turning Center',
            description='Excellent condition CNC lathe.',
            brand='LMW',
            manufacturing_year=2020,
            condition='excellent',
            price=Decimal('1200000.00'),
            location='Vatva GIDC',
            city='Ahmedabad',
            state='Gujarat',
            status='approved',
        )
        self.pending_machine = Machinery.objects.create(
            seller=self.seller,
            category=self.category,
            title='Pending CNC Machine',
            description='Pending approval.',
            brand='Haas',
            manufacturing_year=2021,
            condition='good',
            price=Decimal('900000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='pending',
        )
        self.rejected_machine = Machinery.objects.create(
            seller=self.seller,
            category=self.category,
            title='Rejected CNC Machine',
            description='Rejected.',
            brand='Haas',
            manufacturing_year=2018,
            condition='fair',
            price=Decimal('500000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='rejected',
        )

    def test_1_anonymous_and_non_buyer_cannot_send_enquiry(self):
        send_url = reverse('send_enquiry', args=[self.approved_machine.slug])
        self.assertRedirects(self.client.get(send_url), f"{reverse('login')}?next={send_url}")

        for username in ('enq_seller', 'enq_other_seller', 'enq_admin'):
            self.client.login(username=username, password=self.password)
            self.assertEqual(self.client.get(send_url).status_code, 403)
            self.assertEqual(
                self.client.post(
                    send_url,
                    {'subject': 'Test', 'message': 'Valid enquiry message text', 'phone': '9825011111'},
                ).status_code,
                403,
            )
            self.client.logout()

    def test_2_pending_and_rejected_machinery_cannot_receive_enquiries(self):
        self.client.login(username='enq_buyer', password=self.password)
        for machine in (self.pending_machine, self.rejected_machine):
            url = reverse('send_enquiry', args=[machine.slug])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(
                self.client.post(
                    url,
                    {'subject': 'Test', 'message': 'Valid enquiry message text', 'phone': '9825011111'},
                ).status_code,
                404,
            )

    def test_3_buyer_sends_enquiry_and_duplicate_pending_prevented(self):
        self.client.login(username='enq_buyer', password=self.password)
        send_url = reverse('send_enquiry', args=[self.approved_machine.slug])

        resp = self.client.post(
            send_url,
            {
                'subject': 'Requesting inspection & best price',
                'message': 'We would like to inspect the CNC turning center next week.',
                'phone': '+919825011111',
                'buyer': self.other_buyer.pk,  # Tamper attempt must be ignored
                'seller': self.other_seller.pk,  # Tamper attempt must be ignored
                'status': 'responded',  # Tamper attempt must be ignored
            },
        )
        self.assertRedirects(resp, reverse('buyer_enquiries'))

        enq = Enquiry.objects.get(buyer=self.buyer, machinery=self.approved_machine)
        self.assertEqual(enq.seller, self.seller)
        self.assertEqual(enq.status, 'pending')

        # Duplicate pending submission blocked
        dup_resp = self.client.post(
            send_url,
            {
                'subject': 'Second attempt',
                'message': 'Another message while pending.',
                'phone': '+919825011111',
            },
        )
        self.assertRedirects(dup_resp, reverse('buyer_enquiries'))
        self.assertEqual(Enquiry.objects.filter(buyer=self.buyer, machinery=self.approved_machine).count(), 1)

    def test_4_buyer_visibility_and_cross_buyer_isolation(self):
        enq1 = Enquiry.objects.create(
            buyer=self.buyer,
            machinery=self.approved_machine,
            seller=self.seller,
            subject='Buyer 1 Subject',
            message='Buyer 1 enquiry message details.',
            phone='+919825011111',
        )
        enq2 = Enquiry.objects.create(
            buyer=self.other_buyer,
            machinery=self.approved_machine,
            seller=self.seller,
            subject='Buyer 2 Secret Subject',
            message='Buyer 2 secret message.',
            phone='+919825022222',
        )

        self.client.login(username='enq_buyer', password=self.password)
        list_resp = self.client.get(reverse('buyer_enquiries'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Buyer 1 Subject')
        self.assertNotContains(list_resp, 'Buyer 2 Secret Subject')

        dash_resp = self.client.get(reverse('buyer_dashboard'))
        self.assertEqual(dash_resp.context['total_enquiries'], 1)
        self.assertEqual(dash_resp.context['pending_enquiries'], 1)
        self.assertEqual(dash_resp.context['completed_enquiries'], 0)

        # Own detail -> 200; other buyer's detail -> 403
        self.assertEqual(
            self.client.get(reverse('buyer_enquiry_detail', args=[enq1.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('buyer_enquiry_detail', args=[enq2.pk])).status_code,
            403,
        )

    def test_5_seller_visibility_response_and_status_updates(self):
        enq = Enquiry.objects.create(
            buyer=self.buyer,
            machinery=self.approved_machine,
            seller=self.seller,
            subject='Inspection Schedule',
            message='Can we visit your plant on Friday?',
            phone='+919825011111',
        )

        # Other seller blocked (403) and does not see it in list
        self.client.login(username='enq_other_seller', password=self.password)
        other_list = self.client.get(reverse('seller_enquiries'))
        self.assertEqual(other_list.status_code, 200)
        self.assertNotContains(other_list, 'Inspection Schedule')
        self.assertEqual(
            self.client.get(reverse('seller_enquiry_detail', args=[enq.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse('seller_enquiry_detail', args=[enq.pk]),
                {'status': 'responded', 'seller_response': 'Hacked'},
            ).status_code,
            403,
        )
        self.client.logout()

        # Owning seller sees enquiry & pending count on dashboard
        self.client.login(username='enq_seller', password=self.password)
        dash_resp = self.client.get(reverse('seller_dashboard'))
        self.assertEqual(dash_resp.context['total_enquiries'], 1)
        self.assertEqual(dash_resp.context['pending_enquiries'], 1)

        list_resp = self.client.get(reverse('seller_enquiries'))
        self.assertContains(list_resp, 'Inspection Schedule')
        self.assertContains(list_resp, 'Rohan Mehta')

        # Respond and mark as Responded
        detail_url = reverse('seller_enquiry_detail', args=[enq.pk])
        resp_post = self.client.post(
            detail_url,
            {
                'status': 'responded',
                'seller_response': 'Yes, Friday 11 AM works. Please bring your technician.',
                'buyer': self.other_buyer.pk,  # Must be ignored
            },
        )
        self.assertRedirects(resp_post, detail_url)
        enq.refresh_from_db()
        self.assertEqual(enq.status, 'responded')
        self.assertEqual(enq.buyer, self.buyer)
        self.assertIn('Friday 11 AM', enq.seller_response)

        # Update status to Closed
        close_post = self.client.post(
            detail_url,
            {
                'status': 'closed',
                'seller_response': enq.seller_response,
            },
        )
        self.assertRedirects(close_post, detail_url)
        enq.refresh_from_db()
        self.assertEqual(enq.status, 'closed')

        # Buyer now sees seller response & updated completed count
        self.client.logout()
        self.client.login(username='enq_buyer', password=self.password)
        buyer_detail = self.client.get(reverse('buyer_enquiry_detail', args=[enq.pk]))
        self.assertContains(buyer_detail, 'Friday 11 AM')
        self.assertContains(buyer_detail, 'Closed')
        buyer_dash = self.client.get(reverse('buyer_dashboard'))
        self.assertEqual(buyer_dash.context['completed_enquiries'], 1)
        self.assertEqual(buyer_dash.context['pending_enquiries'], 0)
