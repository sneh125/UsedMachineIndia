import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import SellerProfile

User = get_user_model()
TEMP_MEDIA_ROOT = tempfile.mkdtemp()


def _create_test_png_bytes():
    img = Image.new('RGB', (40, 40), color=(15, 41, 66))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class SellerDashboardPhase4Tests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.password = 'StrongPass@2026!'
        self.seller = User.objects.create_user(
            username='phase4_seller',
            email='phase4_seller@example.com',
            first_name='Manish',
            last_name='Patel',
            phone_number='+919825011111',
            password=self.password,
            role='seller',
        )
        self.seller_profile = SellerProfile.objects.create(
            user=self.seller,
            business_name='Patel Industrial Works',
            business_address='Plot 18, GIDC Naroda',
            city='Ahmedabad',
            state='Gujarat',
        )
        self.other_seller = User.objects.create_user(
            username='other_seller',
            email='other_seller@example.com',
            first_name='Rakesh',
            last_name='Verma',
            phone_number='+919825022222',
            password=self.password,
            role='seller',
        )
        SellerProfile.objects.create(
            user=self.other_seller,
            business_name='Verma Engineering Co',
            business_address='Sector 5, MIDC',
            city='Pune',
            state='Maharashtra',
        )
        self.buyer = User.objects.create_user(
            username='phase4_buyer',
            email='phase4_buyer@example.com',
            password=self.password,
            role='buyer',
        )
        self.admin = User.objects.create_superuser(
            username='phase4_admin',
            email='phase4_admin@example.com',
            password=self.password,
        )

    def test_1_seller_dashboard_access_and_sidebar_links(self):
        self.client.login(username='phase4_seller', password=self.password)
        response = self.client.get(reverse('seller_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome, Manish Patel!')
        self.assertContains(response, 'Patel Industrial Works')
        for label in (
            'Total Machinery Listings',
            'Pending Listings',
            'Approved Listings',
            'Rejected Listings',
            'Sold Machinery',
            'Total Received Enquiries',
        ):
            self.assertContains(response, label)
        for route in (
            'seller_dashboard',
            'seller_profile',
            'seller_machinery',
            'seller_add_machinery',
            'seller_enquiries',
            'change_password',
            'logout',
        ):
            self.assertContains(response, reverse(route))

    def test_2_buyer_and_admin_blocked_from_seller_pages(self):
        seller_routes = (
            'seller_dashboard',
            'seller_profile',
            'seller_machinery',
            'seller_add_machinery',
            'seller_enquiries',
        )
        for username in ('phase4_buyer', 'phase4_admin'):
            self.client.login(username=username, password=self.password)
            for route in seller_routes:
                self.assertEqual(self.client.get(reverse(route)).status_code, 403)
            self.client.logout()

    def test_3_anonymous_redirected_to_login_from_seller_pages(self):
        for route in (
            'seller_dashboard',
            'seller_profile',
            'seller_machinery',
            'seller_add_machinery',
            'seller_enquiries',
        ):
            target = reverse(route)
            resp = self.client.get(target)
            self.assertRedirects(resp, f"{reverse('login')}?next={target}")

    def test_4_seller_profile_display_only_own_data(self):
        self.client.login(username='phase4_seller', password=self.password)
        response = self.client.get(reverse('seller_profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Patel Industrial Works')
        self.assertContains(response, 'phase4_seller@example.com')
        self.assertNotContains(response, 'Verma Engineering Co')
        self.assertNotContains(response, 'other_seller@example.com')

    def test_5_seller_profile_update_validation_and_role_protection(self):
        self.client.login(username='phase4_seller', password=self.password)

        response = self.client.post(
            reverse('seller_profile'),
            {
                'first_name': 'Manishbhai',
                'last_name': 'Patel',
                'username': 'hacked_seller',
                'email': 'manish.updated@example.com',
                'phone_number': '+919825033333',
                'business_name': 'Patel CNC & Machinery Hub',
                'business_address': 'Plot 25, GIDC Naroda, Phase 2',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'gst_number': '24abcde1234f1z5',
                'business_description': 'Dealers in CNC lathes and hydraulic presses.',
                'role': 'buyer',
            },
        )
        self.assertRedirects(response, reverse('seller_profile'))
        self.seller.refresh_from_db()
        self.seller_profile.refresh_from_db()

        self.assertEqual(self.seller.first_name, 'Manishbhai')
        self.assertEqual(self.seller.email, 'manish.updated@example.com')
        self.assertEqual(self.seller.username, 'phase4_seller')
        self.assertEqual(self.seller.role, 'seller')
        self.assertFalse(self.seller.is_staff)
        self.assertEqual(self.seller_profile.business_name, 'Patel CNC & Machinery Hub')
        self.assertEqual(self.seller_profile.gst_number, '24ABCDE1234F1Z5')

        # Duplicate email rejected
        dup_resp = self.client.post(
            reverse('seller_profile'),
            {
                'first_name': 'Manishbhai',
                'last_name': 'Patel',
                'email': 'OTHER_SELLER@example.com',
                'phone_number': '+919825033333',
                'business_name': 'Patel CNC & Machinery Hub',
                'business_address': 'Plot 25',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'An account with this email address already exists.')

        # Invalid GST rejected
        bad_gst_resp = self.client.post(
            reverse('seller_profile'),
            {
                'first_name': 'Manishbhai',
                'last_name': 'Patel',
                'email': 'manish.updated@example.com',
                'phone_number': '+919825033333',
                'business_name': 'Patel CNC & Machinery Hub',
                'business_address': 'Plot 25',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'gst_number': 'INVALIDGST',
            },
        )
        self.assertEqual(bad_gst_resp.status_code, 200)
        self.assertContains(bad_gst_resp, 'Enter a valid 15-character GSTIN')

    def test_6_business_logo_upload_and_validation(self):
        self.client.login(username='phase4_seller', password=self.password)

        valid_logo = SimpleUploadedFile(
            'company_logo.png',
            _create_test_png_bytes(),
            content_type='image/png',
        )
        response = self.client.post(
            reverse('seller_profile'),
            {
                'first_name': 'Manish',
                'last_name': 'Patel',
                'email': 'phase4_seller@example.com',
                'phone_number': '+919825011111',
                'business_name': 'Patel Industrial Works',
                'business_address': 'Plot 18, GIDC Naroda',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'business_logo': valid_logo,
            },
        )
        self.assertRedirects(response, reverse('seller_profile'))
        self.seller_profile.refresh_from_db()
        self.assertTrue(bool(self.seller_profile.business_logo))
        self.assertIn('sellers/logos/', self.seller_profile.business_logo.name)

        # Invalid extension rejected
        bad_file = SimpleUploadedFile(
            'malware.txt',
            b'not an image',
            content_type='text/plain',
        )
        bad_resp = self.client.post(
            reverse('seller_profile'),
            {
                'first_name': 'Manish',
                'last_name': 'Patel',
                'email': 'phase4_seller@example.com',
                'phone_number': '+919825011111',
                'business_name': 'Patel Industrial Works',
                'business_address': 'Plot 18, GIDC Naroda',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'business_logo': bad_file,
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'Upload a valid image.')

    def test_7_my_machinery_and_add_machinery_page(self):
        self.client.login(username='phase4_seller', password=self.password)
        resp = self.client.get(reverse('seller_machinery'))
        self.assertEqual(resp.status_code, 200)
        for col in ('Image', 'Title', 'Category', 'Price', 'City', 'Status', 'Created Date', 'Actions'):
            self.assertContains(resp, col)
        self.assertContains(resp, 'No Machinery Listed Yet')

        add_resp = self.client.get(reverse('seller_add_machinery'))
        self.assertEqual(add_resp.status_code, 200)
        self.assertContains(add_resp, 'Add Industrial Machinery')

    def test_8_received_enquiries_empty_state(self):
        self.client.login(username='phase4_seller', password=self.password)
        resp = self.client.get(reverse('seller_enquiries'))
        self.assertEqual(resp.status_code, 200)
        for col in ('Buyer Name', 'Machinery Name', 'Subject', 'Enquiry Date', 'Enquiry Status'):
            self.assertContains(resp, col)
        self.assertContains(resp, 'No Received Enquiries')

    def test_9_seller_change_password_and_logout(self):
        self.client.login(username='phase4_seller', password=self.password)
        get_resp = self.client.get(reverse('change_password'))
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'Seller Portal')

        new_pw = 'SellerNewPass@2026!'
        post_resp = self.client.post(
            reverse('change_password'),
            {
                'old_password': self.password,
                'new_password1': new_pw,
                'new_password2': new_pw,
            },
        )
        self.assertRedirects(post_resp, reverse('seller_dashboard'))
        self.seller.refresh_from_db()
        self.assertTrue(self.seller.check_password(new_pw))

        logout_resp = self.client.post(reverse('logout'))
        self.assertRedirects(logout_resp, reverse('home'))
        self.assertFalse(logout_resp.wsgi_request.user.is_authenticated)
