import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from sellers.models import SellerProfile

User = get_user_model()


class AuthenticationPhase2Tests(TestCase):
    def setUp(self):
        self.password = 'StrongPass@2026!'
        self.buyer = User.objects.create_user(
            username='buyer_user',
            email='buyer@example.com',
            first_name='Ramesh',
            last_name='Patel',
            phone_number='+919876543210',
            password=self.password,
            role='buyer',
        )
        self.seller = User.objects.create_user(
            username='seller_user',
            email='seller@example.com',
            first_name='Suresh',
            last_name='Shah',
            phone_number='+919876543211',
            password=self.password,
            role='seller',
        )
        SellerProfile.objects.create(
            user=self.seller,
            business_name='Shah Engineering Works',
            business_address='Plot 10, GIDC Vatva',
            city='Ahmedabad',
            state='Gujarat',
        )
        self.admin = User.objects.create_superuser(
            username='admin_user',
            email='admin@example.com',
            password=self.password,
        )

    def test_1_buyer_registration(self):
        response = self.client.post(
            reverse('buyer_register'),
            {
                'first_name': 'Amit',
                'last_name': 'Desai',
                'username': 'amit_buyer',
                'email': 'amit@example.com',
                'phone_number': '9876501234',
                'password1': self.password,
                'password2': self.password,
                'role': 'admin',  # Should be ignored; role forced to buyer
            },
        )
        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='amit_buyer')
        self.assertEqual(user.role, 'buyer')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_2_seller_registration_creates_profile_atomically(self):
        response = self.client.post(
            reverse('seller_register'),
            {
                'first_name': 'Vikram',
                'last_name': 'Mehta',
                'username': 'vikram_seller',
                'email': 'vikram@example.com',
                'phone_number': '9876509999',
                'business_name': 'Mehta Machines Pvt Ltd',
                'business_address': 'MIDC Bhosari, Sector 7',
                'city': 'Pune',
                'state': 'Maharashtra',
                'password1': self.password,
                'password2': self.password,
            },
        )
        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='vikram_seller')
        self.assertEqual(user.role, 'seller')
        self.assertTrue(hasattr(user, 'seller_profile'))
        self.assertEqual(user.seller_profile.business_name, 'Mehta Machines Pvt Ltd')

        # Verify transaction rollback if SellerProfile creation fails
        with patch(
            'accounts.forms.SellerProfile.objects.create',
            side_effect=RuntimeError('Simulated DB failure'),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    reverse('seller_register'),
                    {
                        'first_name': 'Rollback',
                        'last_name': 'Test',
                        'username': 'rollback_seller',
                        'email': 'rollback@example.com',
                        'phone_number': '9876508888',
                        'business_name': 'Rollback Works',
                        'business_address': 'Address',
                        'city': 'Surat',
                        'state': 'Gujarat',
                        'password1': self.password,
                        'password2': self.password,
                    },
                )
        self.assertFalse(User.objects.filter(username='rollback_seller').exists())

    def test_3_duplicate_email_validation(self):
        response = self.client.post(
            reverse('buyer_register'),
            {
                'first_name': 'Dup',
                'last_name': 'Email',
                'username': 'new_unique_user',
                'email': 'BUYER@example.com',
                'phone_number': '9876501111',
                'password1': self.password,
                'password2': self.password,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'An account with this email address already exists.')

    def test_4_duplicate_username_validation(self):
        response = self.client.post(
            reverse('buyer_register'),
            {
                'first_name': 'Dup',
                'last_name': 'User',
                'username': 'BUYER_USER',
                'email': 'unique_email@example.com',
                'phone_number': '9876501112',
                'password1': self.password,
                'password2': self.password,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This username is already taken.')

    def test_5_incorrect_login(self):
        response = self.client.post(
            reverse('login'),
            {
                'identifier': 'buyer_user',
                'password': 'WrongPassword123!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username/email or password.')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_6_correct_buyer_login_by_username_and_email(self):
        resp_username = self.client.post(
            reverse('login'),
            {'identifier': 'buyer_user', 'password': self.password},
        )
        self.assertRedirects(resp_username, reverse('buyer_dashboard'))
        self.client.post(reverse('logout'))

        resp_email = self.client.post(
            reverse('login'),
            {'identifier': 'buyer@example.com', 'password': self.password, 'remember_me': 'on'},
        )
        self.assertRedirects(resp_email, reverse('buyer_dashboard'))

    def test_7_correct_seller_login(self):
        response = self.client.post(
            reverse('login'),
            {'identifier': 'seller@example.com', 'password': self.password},
        )
        self.assertRedirects(response, reverse('seller_dashboard'))

    def test_8_logout_requires_post_and_redirects_home(self):
        self.client.login(username='buyer_user', password=self.password)
        get_resp = self.client.get(reverse('logout'))
        self.assertEqual(get_resp.status_code, 405)

        post_resp = self.client.post(reverse('logout'))
        self.assertRedirects(post_resp, reverse('home'))
        self.assertFalse(post_resp.wsgi_request.user.is_authenticated)

    def test_9_and_10_forgot_password_and_password_reset(self):
        forgot_resp = self.client.post(
            reverse('password_reset'),
            {'email': 'buyer@example.com'},
        )
        self.assertRedirects(forgot_resp, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)

        match = re.search(r'(/accounts/reset/[^\s]+)', mail.outbox[0].body)
        self.assertIsNotNone(match)
        reset_path = match.group(1)

        confirm_get = self.client.get(reset_path)
        self.assertEqual(confirm_get.status_code, 302)
        target_url = confirm_get.url
        self.assertEqual(self.client.get(target_url).status_code, 200)

        new_pw = 'NewResetPass@2026!'
        reset_post = self.client.post(
            target_url,
            {'new_password1': new_pw, 'new_password2': new_pw},
            follow=True,
        )
        self.assertRedirects(reset_post, reverse('password_reset_complete'))

        self.buyer.refresh_from_db()
        self.assertTrue(self.buyer.check_password(new_pw))

    def test_11_change_password(self):
        self.client.login(username='buyer_user', password=self.password)
        new_pw = 'ChangedPass@2026!'
        response = self.client.post(
            reverse('change_password'),
            {
                'old_password': self.password,
                'new_password1': new_pw,
                'new_password2': new_pw,
            },
        )
        self.assertRedirects(response, reverse('buyer_dashboard'))
        self.buyer.refresh_from_db()
        self.assertTrue(self.buyer.check_password(new_pw))

    def test_12_buyer_cannot_access_seller_or_management_dashboard(self):
        self.client.login(username='buyer_user', password=self.password)
        self.assertEqual(self.client.get(reverse('seller_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('management_dashboard')).status_code, 403)

    def test_13_seller_cannot_access_buyer_or_management_dashboard(self):
        self.client.login(username='seller_user', password=self.password)
        self.assertEqual(self.client.get(reverse('buyer_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('management_dashboard')).status_code, 403)

    def test_14_anonymous_dashboard_access_redirects_to_login(self):
        for route_name in ('buyer_dashboard', 'seller_dashboard', 'management_dashboard', 'change_password'):
            target = reverse(route_name)
            resp = self.client.get(target)
            self.assertRedirects(resp, f"{reverse('login')}?next={target}")

    def test_15_admin_authentication_and_management_dashboard(self):
        resp = self.client.post(
            reverse('login'),
            {'identifier': 'admin_user', 'password': self.password},
        )
        self.assertRedirects(resp, reverse('management_dashboard'))
        self.assertEqual(self.client.get(reverse('management_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('buyer_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('seller_dashboard')).status_code, 403)


class BuyerDashboardPhase3Tests(TestCase):
    def setUp(self):
        self.password = 'StrongPass@2026!'
        self.buyer = User.objects.create_user(
            username='phase3_buyer',
            email='phase3_buyer@example.com',
            first_name='Kiran',
            last_name='Joshi',
            phone_number='+919825012345',
            password=self.password,
            role='buyer',
        )
        self.other_buyer = User.objects.create_user(
            username='other_buyer',
            email='other_buyer@example.com',
            first_name='Nikhil',
            last_name='Rao',
            phone_number='+919825099999',
            password=self.password,
            role='buyer',
        )
        self.seller = User.objects.create_user(
            username='phase3_seller',
            email='phase3_seller@example.com',
            password=self.password,
            role='seller',
        )
        self.admin = User.objects.create_superuser(
            username='phase3_admin',
            email='phase3_admin@example.com',
            password=self.password,
        )

    def test_buyer_dashboard_access_and_sidebar_links(self):
        self.client.login(username='phase3_buyer', password=self.password)
        response = self.client.get(reverse('buyer_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome, Kiran Joshi!')
        self.assertContains(response, 'Total Enquiries')
        self.assertContains(response, 'Pending Enquiries')
        self.assertContains(response, 'Completed Enquiries')
        self.assertContains(response, reverse('buyer_enquiries'))
        self.assertContains(response, reverse('buyer_profile'))
        self.assertContains(response, reverse('change_password'))
        self.assertContains(response, reverse('logout'))

    def test_seller_and_admin_blocked_from_buyer_pages(self):
        for username in ('phase3_seller', 'phase3_admin'):
            self.client.login(username=username, password=self.password)
            for route in ('buyer_dashboard', 'buyer_profile', 'buyer_enquiries'):
                self.assertEqual(self.client.get(reverse(route)).status_code, 403)
            self.client.logout()

    def test_anonymous_redirected_to_login_from_buyer_pages(self):
        for route in ('buyer_dashboard', 'buyer_profile', 'buyer_enquiries'):
            target = reverse(route)
            resp = self.client.get(target)
            self.assertRedirects(resp, f"{reverse('login')}?next={target}")

    def test_buyer_profile_display_only_own_data(self):
        self.client.login(username='phase3_buyer', password=self.password)
        response = self.client.get(reverse('buyer_profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'phase3_buyer@example.com')
        self.assertNotContains(response, 'other_buyer@example.com')

    def test_buyer_profile_update_validation_and_role_protection(self):
        self.client.login(username='phase3_buyer', password=self.password)

        # Valid update + attempt to tamper with role/username
        response = self.client.post(
            reverse('buyer_profile'),
            {
                'first_name': 'Kiranbhai',
                'last_name': 'Joshi',
                'username': 'hacked_username',
                'email': 'kiran.updated@example.com',
                'phone_number': '+919825054321',
                'role': 'seller',
            },
        )
        self.assertRedirects(response, reverse('buyer_profile'))
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.first_name, 'Kiranbhai')
        self.assertEqual(self.buyer.email, 'kiran.updated@example.com')
        self.assertEqual(self.buyer.username, 'phase3_buyer')
        self.assertEqual(self.buyer.role, 'buyer')
        self.assertFalse(self.buyer.is_staff)

        # Duplicate email rejected
        dup_resp = self.client.post(
            reverse('buyer_profile'),
            {
                'first_name': 'Kiranbhai',
                'last_name': 'Joshi',
                'email': 'OTHER_BUYER@example.com',
                'phone_number': '+919825054321',
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'An account with this email address already exists.')

        # Invalid phone rejected
        bad_phone_resp = self.client.post(
            reverse('buyer_profile'),
            {
                'first_name': 'Kiranbhai',
                'last_name': 'Joshi',
                'email': 'kiran.updated@example.com',
                'phone_number': '123',
            },
        )
        self.assertEqual(bad_phone_resp.status_code, 200)
        self.assertContains(bad_phone_resp, 'Enter a valid phone number (10 to 15 digits).')

    def test_buyer_change_password_renders_sidebar_and_updates(self):
        self.client.login(username='phase3_buyer', password=self.password)
        get_resp = self.client.get(reverse('change_password'))
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'Buyer Portal')

        new_pw = 'BuyerNewPass@2026!'
        post_resp = self.client.post(
            reverse('change_password'),
            {
                'old_password': self.password,
                'new_password1': new_pw,
                'new_password2': new_pw,
            },
        )
        self.assertRedirects(post_resp, reverse('buyer_dashboard'))
        self.buyer.refresh_from_db()
        self.assertTrue(self.buyer.check_password(new_pw))

    def test_buyer_enquiries_empty_state(self):
        self.client.login(username='phase3_buyer', password=self.password)
        response = self.client.get(reverse('buyer_enquiries'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Machinery Name')
        self.assertContains(response, 'Subject')
        self.assertContains(response, 'Seller')
        self.assertContains(response, 'Enquiry Date')
        self.assertContains(response, 'Enquiry Status')
        self.assertContains(response, 'No Enquiries Found')
