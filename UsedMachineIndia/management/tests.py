from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from enquiries.models import Enquiry
from machinery.models import Machinery, MachineryCategory
from sellers.models import SellerProfile

User = get_user_model()


class AdminManagementPhase8Tests(TestCase):
    def setUp(self):
        self.password = 'StrongPass@2026!'
        self.admin = User.objects.create_superuser(
            username='mgmt_admin',
            email='mgmt_admin@example.com',
            password=self.password,
        )
        self.other_staff = User.objects.create_user(
            username='mgmt_staff',
            email='mgmt_staff@example.com',
            password=self.password,
            is_staff=True,
        )
        self.buyer = User.objects.create_user(
            username='mgmt_buyer',
            email='mgmt_buyer@example.com',
            first_name='Amit',
            last_name='Joshi',
            phone_number='+919825011111',
            password=self.password,
            role='buyer',
        )
        self.seller = User.objects.create_user(
            username='mgmt_seller',
            email='mgmt_seller@example.com',
            first_name='Suresh',
            last_name='Patel',
            phone_number='+919825022222',
            password=self.password,
            role='seller',
        )
        SellerProfile.objects.create(
            user=self.seller,
            business_name='Patel Heavy Engineering',
            business_address='GIDC Vatva',
            city='Ahmedabad',
            state='Gujarat',
        )

        self.cat_cnc = MachineryCategory.objects.create(name='CNC Machines', is_active=True)
        self.cat_unused = MachineryCategory.objects.create(name='Unused Category', is_active=True)

        self.pending_machine = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='LMW CNC Lathe',
            description='Pending review.',
            brand='LMW',
            model_number='LL20T',
            manufacturing_year=2020,
            condition='good',
            price=Decimal('900000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='pending',
        )
        self.approved_machine = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Approved Hydraulic Press',
            description='Approved listing.',
            brand='HMT',
            model_number='HP100',
            manufacturing_year=2019,
            condition='excellent',
            price=Decimal('600000.00'),
            location='Naroda',
            city='Ahmedabad',
            state='Gujarat',
            status='approved',
        )
        self.enquiry = Enquiry.objects.create(
            buyer=self.buyer,
            machinery=self.approved_machine,
            seller=self.seller,
            subject='Price Quote Request',
            message='Please share best price and availability.',
            phone='+919825011111',
            status='pending',
        )

    def test_1_unauthorized_access_blocked_for_anonymous_buyer_and_seller(self):
        protected_gets = [
            reverse('management_dashboard'),
            reverse('management_buyers'),
            reverse('management_sellers'),
            reverse('management_machinery_list'),
            reverse('management_categories'),
            reverse('management_enquiries'),
        ]
        for url in protected_gets:
            self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

        for username in ('mgmt_buyer', 'mgmt_seller'):
            self.client.login(username=username, password=self.password)
            for url in protected_gets:
                self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(
                self.client.post(reverse('management_machinery_approve', args=[self.pending_machine.pk])).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(reverse('management_buyer_toggle_status', args=[self.buyer.pk])).status_code,
                403,
            )
            self.client.logout()

    def test_2_admin_dashboard_real_statistics(self):
        self.client.login(username='mgmt_admin', password=self.password)
        resp = self.client.get(reverse('management_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['total_buyers'], 1)
        self.assertEqual(resp.context['total_sellers'], 1)
        self.assertEqual(resp.context['total_machinery'], 2)
        self.assertEqual(resp.context['pending_machinery'], 1)
        self.assertEqual(resp.context['approved_machinery'], 1)
        self.assertEqual(resp.context['rejected_machinery'], 0)
        self.assertEqual(resp.context['sold_machinery'], 0)
        self.assertEqual(resp.context['total_enquiries'], 1)
        self.assertEqual(resp.context['pending_enquiries'], 1)
        self.assertEqual(resp.context['responded_enquiries'], 0)
        self.assertContains(resp, 'LMW CNC Lathe')
        self.assertContains(resp, 'Price Quote Request')

    def test_3_buyer_management_search_detail_toggle_and_staff_protection(self):
        self.client.login(username='mgmt_admin', password=self.password)
        list_resp = self.client.get(reverse('management_buyers'), {'q': 'amit'})
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Amit Joshi')

        detail_resp = self.client.get(reverse('management_buyer_detail', args=[self.buyer.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'mgmt_buyer@example.com')

        # Deactivate buyer via POST
        self.assertEqual(
            self.client.get(reverse('management_buyer_toggle_status', args=[self.buyer.pk])).status_code,
            405,
        )
        toggle_resp = self.client.post(reverse('management_buyer_toggle_status', args=[self.buyer.pk]))
        self.assertRedirects(toggle_resp, reverse('management_buyers'))
        self.buyer.refresh_from_db()
        self.assertFalse(self.buyer.is_active)

        # Admin cannot deactivate self or other staff via buyer toggle
        self.assertEqual(
            self.client.post(reverse('management_buyer_toggle_status', args=[self.admin.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('management_buyer_toggle_status', args=[self.other_staff.pk])).status_code,
            403,
        )

    def test_4_seller_management_search_detail_and_toggle_preserves_machinery(self):
        self.client.login(username='mgmt_admin', password=self.password)
        list_resp = self.client.get(reverse('management_sellers'), {'q': 'Patel Heavy'})
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Patel Heavy Engineering')

        detail_resp = self.client.get(reverse('management_seller_detail', args=[self.seller.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'LMW CNC Lathe')

        self.client.post(reverse('management_seller_toggle_status', args=[self.seller.pk]))
        self.seller.refresh_from_db()
        self.assertFalse(self.seller.is_active)
        # Seller machinery must not be deleted
        self.assertEqual(Machinery.objects.filter(seller=self.seller).count(), 2)

    def test_5_machinery_approval_rejection_sold_edit_delete_and_filters(self):
        self.client.login(username='mgmt_admin', password=self.password)

        # Filter & search
        filt_resp = self.client.get(
            reverse('management_machinery_list'),
            {'q': 'LL20T', 'status': 'pending', 'category': self.cat_cnc.slug},
        )
        self.assertEqual(filt_resp.status_code, 200)
        self.assertContains(filt_resp, 'LMW CNC Lathe')
        self.assertNotContains(filt_resp, 'Approved Hydraulic Press')

        # Approve pending listing
        self.client.post(reverse('management_machinery_approve', args=[self.pending_machine.pk]))
        self.pending_machine.refresh_from_db()
        self.assertEqual(self.pending_machine.status, 'approved')

        # Reject with reason
        self.client.post(
            reverse('management_machinery_reject', args=[self.pending_machine.pk]),
            {'rejection_reason': 'Incomplete machine photos.'},
        )
        self.pending_machine.refresh_from_db()
        self.assertEqual(self.pending_machine.status, 'rejected')
        self.assertEqual(self.pending_machine.rejection_reason, 'Incomplete machine photos.')

        # Mark sold
        self.client.post(reverse('management_machinery_mark_sold', args=[self.approved_machine.pk]))
        self.approved_machine.refresh_from_db()
        self.assertEqual(self.approved_machine.status, 'sold')

        # Edit
        edit_resp = self.client.post(
            reverse('management_machinery_edit', args=[self.pending_machine.pk]),
            {
                'title': 'LMW CNC Lathe Edited',
                'category': self.cat_cnc.pk,
                'description': 'Updated by admin.',
                'brand': 'LMW',
                'model_number': 'LL20T',
                'manufacturing_year': 2020,
                'condition': 'excellent',
                'price': '950000.00',
                'location': 'Vatva',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'specifications': 'Specs',
                'status': 'approved',
                'rejection_reason': '',
            },
        )
        self.assertRedirects(
            edit_resp,
            reverse('management_machinery_detail', args=[self.pending_machine.pk]),
        )
        self.pending_machine.refresh_from_db()
        self.assertEqual(self.pending_machine.title, 'LMW CNC Lathe Edited')
        self.assertEqual(self.pending_machine.status, 'approved')

        # Delete
        self.client.post(reverse('management_machinery_delete', args=[self.pending_machine.pk]))
        self.assertFalse(Machinery.objects.filter(pk=self.pending_machine.pk).exists())

    def test_6_category_management_and_safe_deletion(self):
        self.client.login(username='mgmt_admin', password=self.password)

        # Add category
        add_resp = self.client.post(
            reverse('management_category_add'),
            {'name': 'Air Compressors', 'description': 'Rotary screw compressors', 'is_active': 'on'},
        )
        self.assertRedirects(add_resp, reverse('management_categories'))
        new_cat = MachineryCategory.objects.get(name='Air Compressors')

        # Edit & toggle
        self.client.post(
            reverse('management_category_edit', args=[new_cat.pk]),
            {'name': 'Air Compressors & Dryers', 'description': 'Updated', 'is_active': 'on'},
        )
        new_cat.refresh_from_db()
        self.assertEqual(new_cat.name, 'Air Compressors & Dryers')

        self.client.post(reverse('management_category_toggle', args=[new_cat.pk]))
        new_cat.refresh_from_db()
        self.assertFalse(new_cat.is_active)

        # Linked category cannot be deleted
        self.client.post(reverse('management_category_delete', args=[self.cat_cnc.pk]))
        self.assertTrue(MachineryCategory.objects.filter(pk=self.cat_cnc.pk).exists())

        # Unused category can be deleted
        self.client.post(reverse('management_category_delete', args=[self.cat_unused.pk]))
        self.assertFalse(MachineryCategory.objects.filter(pk=self.cat_unused.pk).exists())

    def test_7_enquiry_management_monitoring(self):
        self.client.login(username='mgmt_admin', password=self.password)
        resp = self.client.get(
            reverse('management_enquiries'),
            {'q': 'Quote', 'status': 'pending'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Price Quote Request')

        detail = self.client.get(reverse('management_enquiry_detail', args=[self.enquiry.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Please share best price and availability.')


    def test_8_phase9_security_and_bugfix_regressions(self):
        # 1. Deactivated buyer cannot log in
        self.client.login(username='mgmt_admin', password=self.password)
        self.client.post(reverse('management_buyer_toggle_status', args=[self.buyer.pk]))
        self.client.logout()

        login_resp = self.client.post(
            reverse('login'),
            {'identifier': 'mgmt_buyer', 'password': self.password},
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'This account is inactive.')
        self.assertFalse(login_resp.wsgi_request.user.is_authenticated)

        # 2. CategoryForm rejects non-image uploads
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.login(username='mgmt_admin', password=self.password)
        bad_file = SimpleUploadedFile('script.txt', b'bad content', content_type='text/plain')
        cat_resp = self.client.post(
            reverse('management_category_add'),
            {'name': 'Bad Img Cat', 'description': 'Desc', 'image': bad_file, 'is_active': 'on'},
        )
        self.assertEqual(cat_resp.status_code, 200)
        self.assertFalse(MachineryCategory.objects.filter(name='Bad Img Cat').exists())

        # 3. Rejected listing shows reason to seller, and seller edit clears rejection_reason
        self.client.post(
            reverse('management_machinery_reject', args=[self.pending_machine.pk]),
            {'rejection_reason': 'Missing serial plate photo.'},
        )
        self.client.logout()

        self.client.login(username='mgmt_seller', password=self.password)
        detail_resp = self.client.get(reverse('machinery_detail', args=[self.pending_machine.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Missing serial plate photo.')

        edit_resp = self.client.post(
            reverse('seller_edit_machinery', args=[self.pending_machine.slug]),
            {
                'title': 'LMW CNC Lathe Resubmitted',
                'category': self.cat_cnc.pk,
                'description': 'Added serial plate details.',
                'brand': 'LMW',
                'model_number': 'LL20T',
                'manufacturing_year': 2020,
                'condition': 'good',
                'price': '900000.00',
                'location': 'Vatva',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'specifications': 'Specs',
            },
        )
        self.assertRedirects(edit_resp, reverse('seller_machinery'))
        self.pending_machine.refresh_from_db()
        self.assertEqual(self.pending_machine.status, 'pending')
        self.assertEqual(self.pending_machine.rejection_reason, '')
