import io
import shutil
import tempfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from sellers.models import SellerProfile

from .models import Machinery, MachineryCategory, MachineryImage

User = get_user_model()
TEMP_MEDIA_ROOT = tempfile.mkdtemp()


def _create_test_png(name='machine.png'):
    img = Image.new('RGB', (60, 60), color=(20, 60, 100))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class MachineryPhase5Tests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.password = 'StrongPass@2026!'
        self.seller = User.objects.create_user(
            username='m_seller',
            email='m_seller_private@example.com',
            first_name='Suresh',
            last_name='Patel',
            phone_number='+919825098765',
            password=self.password,
            role='seller',
        )
        SellerProfile.objects.create(
            user=self.seller,
            business_name='Patel Heavy Machines',
            business_address='Private Plot 99, GIDC',
            city='Ahmedabad',
            state='Gujarat',
            business_description='Trusted CNC and press dealer.',
        )
        self.other_seller = User.objects.create_user(
            username='m_other_seller',
            email='m_other_seller@example.com',
            password=self.password,
            role='seller',
        )
        self.buyer = User.objects.create_user(
            username='m_buyer',
            email='m_buyer@example.com',
            password=self.password,
            role='buyer',
        )
        self.admin = User.objects.create_superuser(
            username='m_admin',
            email='m_admin@example.com',
            password=self.password,
        )

        self.cat_cnc = MachineryCategory.objects.create(
            name='CNC Machines',
            description='Precision turning and milling machines.',
            is_active=True,
        )
        self.cat_press = MachineryCategory.objects.create(
            name='Hydraulic Presses',
            description='Heavy metal forming presses.',
            is_active=True,
        )
        self.cat_inactive = MachineryCategory.objects.create(
            name='Archived Category',
            is_active=False,
        )

    def test_1_category_creation_uniqueness_and_listing(self):
        self.assertEqual(self.cat_cnc.slug, 'cnc-machines')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                MachineryCategory.objects.create(name='CNC Machines')

        resp = self.client.get(reverse('machinery_categories'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'CNC Machines')
        self.assertContains(resp, 'Hydraulic Presses')
        self.assertNotContains(resp, 'Archived Category')

    def test_2_seller_machinery_creation_multiple_images_and_forced_pending(self):
        self.client.login(username='m_seller', password=self.password)
        resp = self.client.post(
            reverse('seller_add_machinery'),
            {
                'title': 'LMW Smarturn CNC Lathe',
                'category': self.cat_cnc.pk,
                'description': 'Well-maintained CNC turning center.',
                'brand': 'LMW',
                'model_number': 'LL20T-L5',
                'manufacturing_year': 2020,
                'condition': 'excellent',
                'price': '1250000.00',
                'negotiable': 'on',
                'location': 'GIDC Vatva Phase 2',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'specifications': 'Swing 400mm, Fanuc 0i-TF',
                'status': 'approved',  # Attempted tamper must be ignored
                'images': [_create_test_png('front.png'), _create_test_png('side.png')],
            },
        )
        self.assertRedirects(resp, reverse('seller_machinery'))
        machine = Machinery.objects.get(title='LMW Smarturn CNC Lathe')
        self.assertEqual(machine.seller, self.seller)
        self.assertEqual(machine.status, 'pending')
        self.assertEqual(machine.images.count(), 2)

        # Invalid image rejected
        bad_file = SimpleUploadedFile('bad.txt', b'not-an-image', content_type='text/plain')
        bad_resp = self.client.post(
            reverse('seller_add_machinery'),
            {
                'title': 'Invalid Image Machine',
                'category': self.cat_cnc.pk,
                'description': 'Test',
                'brand': 'Haas',
                'manufacturing_year': 2021,
                'condition': 'good',
                'price': '500000',
                'location': 'MIDC',
                'city': 'Pune',
                'state': 'Maharashtra',
                'images': [bad_file],
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'unsupported format')
        self.assertFalse(Machinery.objects.filter(title='Invalid Image Machine').exists())

    def test_3_seller_my_machinery_isolation_and_dashboard_counts(self):
        Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Seller One CNC',
            description='Desc',
            brand='LMW',
            manufacturing_year=2019,
            condition='good',
            price=Decimal('900000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='approved',
        )
        Machinery.objects.create(
            seller=self.seller,
            category=self.cat_press,
            title='Seller One Press',
            description='Desc',
            brand='HMT',
            manufacturing_year=2018,
            condition='fair',
            price=Decimal('450000.00'),
            location='Naroda',
            city='Ahmedabad',
            state='Gujarat',
            status='pending',
        )
        Machinery.objects.create(
            seller=self.other_seller,
            category=self.cat_cnc,
            title='Other Seller Machine',
            description='Desc',
            brand='Haas',
            manufacturing_year=2022,
            condition='new',
            price=Decimal('1500000.00'),
            location='Bhosari',
            city='Pune',
            state='Maharashtra',
            status='approved',
        )

        self.client.login(username='m_seller', password=self.password)
        my_resp = self.client.get(reverse('seller_machinery'))
        self.assertEqual(my_resp.status_code, 200)
        self.assertContains(my_resp, 'Seller One CNC')
        self.assertContains(my_resp, 'Seller One Press')
        self.assertNotContains(my_resp, 'Other Seller Machine')

        dash_resp = self.client.get(reverse('seller_dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertEqual(dash_resp.context['total_listings'], 2)
        self.assertEqual(dash_resp.context['approved_listings'], 1)
        self.assertEqual(dash_resp.context['pending_listings'], 1)

    def test_4_edit_and_delete_permissions_and_status_reset(self):
        machine = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Approved CNC',
            description='Original desc',
            brand='LMW',
            manufacturing_year=2020,
            condition='good',
            price=Decimal('1000000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='approved',
        )
        img = MachineryImage.objects.create(machinery=machine, image=_create_test_png('old.png'))

        # Other seller blocked with 403
        self.client.login(username='m_other_seller', password=self.password)
        self.assertEqual(
            self.client.get(reverse('seller_edit_machinery', args=[machine.slug])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('seller_delete_machinery', args=[machine.slug])).status_code,
            403,
        )
        self.client.logout()

        # Owner edits listing -> status resets to pending
        self.client.login(username='m_seller', password=self.password)
        edit_resp = self.client.post(
            reverse('seller_edit_machinery', args=[machine.slug]),
            {
                'title': 'Approved CNC Updated',
                'category': self.cat_cnc.pk,
                'description': 'Updated desc',
                'brand': 'LMW',
                'model_number': 'M1',
                'manufacturing_year': 2020,
                'condition': 'excellent',
                'price': '1100000.00',
                'location': 'Vatva',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'specifications': 'Updated specs',
                'status': 'approved',  # Must be ignored; resets to pending
                'delete_images': [str(img.id)],
                'images': [_create_test_png('new.png')],
            },
        )
        self.assertRedirects(edit_resp, reverse('seller_machinery'))
        machine.refresh_from_db()
        self.assertEqual(machine.title, 'Approved CNC Updated')
        self.assertEqual(machine.status, 'pending')
        self.assertEqual(machine.images.count(), 1)

        # GET delete rejected (405), POST deletes
        self.assertEqual(
            self.client.get(reverse('seller_delete_machinery', args=[machine.slug])).status_code,
            405,
        )
        del_resp = self.client.post(reverse('seller_delete_machinery', args=[machine.slug]))
        self.assertRedirects(del_resp, reverse('seller_machinery'))
        self.assertFalse(Machinery.objects.filter(pk=machine.pk).exists())

    def test_5_public_listing_and_detail_visibility_and_privacy(self):
        # Empty state first
        empty_resp = self.client.get(reverse('machinery_list'))
        self.assertEqual(empty_resp.status_code, 200)
        self.assertContains(empty_resp, 'No Approved Machinery Available')

        approved_cnc = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Public Approved CNC',
            description='Ready for inspection.',
            brand='LMW',
            manufacturing_year=2021,
            condition='excellent',
            price=Decimal('1300000.00'),
            negotiable=True,
            location='GIDC Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='approved',
        )
        pending_press = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_press,
            title='Hidden Pending Press',
            description='Pending approval.',
            brand='HMT',
            manufacturing_year=2019,
            condition='good',
            price=Decimal('600000.00'),
            location='GIDC Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='pending',
        )

        list_resp = self.client.get(reverse('machinery_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Public Approved CNC')
        self.assertNotContains(list_resp, 'Hidden Pending Press')

        cat_resp = self.client.get(reverse('machinery_by_category', args=[self.cat_cnc.slug]))
        self.assertEqual(cat_resp.status_code, 200)
        self.assertContains(cat_resp, 'Public Approved CNC')

        # Detail page: approved visible, private email/phone NOT exposed
        detail_resp = self.client.get(reverse('machinery_detail', args=[approved_cnc.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Patel Heavy Machines')
        self.assertContains(detail_resp, 'Contact Seller / Send Enquiry')
        self.assertNotContains(detail_resp, 'm_seller_private@example.com')
        self.assertNotContains(detail_resp, '+919825098765')

        # Pending detail hidden from anonymous & buyers (404), visible to owning seller (200)
        self.assertEqual(
            self.client.get(reverse('machinery_detail', args=[pending_press.slug])).status_code,
            404,
        )
        self.client.login(username='m_buyer', password=self.password)
        self.assertEqual(
            self.client.get(reverse('machinery_detail', args=[pending_press.slug])).status_code,
            404,
        )
        self.client.logout()

        self.client.login(username='m_seller', password=self.password)
        self.assertEqual(
            self.client.get(reverse('machinery_detail', args=[pending_press.slug])).status_code,
            200,
        )

    def test_6_unauthorized_access_prevention_on_seller_machinery_routes(self):
        machine = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Auth Guard Machine',
            description='Desc',
            brand='LMW',
            manufacturing_year=2020,
            condition='good',
            price=Decimal('750000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
        )
        protected = [
            reverse('seller_machinery'),
            reverse('seller_add_machinery'),
            reverse('seller_edit_machinery', args=[machine.slug]),
        ]
        # Anonymous -> login redirect
        for url in protected:
            self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

        # Buyer & Admin -> 403
        for username in ('m_buyer', 'm_admin'):
            self.client.login(username=username, password=self.password)
            for url in protected:
                self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(
                self.client.post(reverse('seller_delete_machinery', args=[machine.slug])).status_code,
                403,
            )
            self.client.logout()


class MachinerySearchFilterPhase6Tests(TestCase):
    def setUp(self):
        self.seller = User.objects.create_user(
            username='p6_seller',
            email='p6_seller@example.com',
            password='StrongPass@2026!',
            role='seller',
        )
        self.cat_cnc = MachineryCategory.objects.create(name='CNC Machines', is_active=True)
        self.cat_press = MachineryCategory.objects.create(name='Hydraulic Presses', is_active=True)

        self.cnc_ahm = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='LMW Smarturn CNC Lathe',
            description='Precision fanuc controlled turning center',
            brand='LMW',
            model_number='LL20T-L5',
            manufacturing_year=2020,
            condition='good',
            price=Decimal('450000.00'),
            location='Vatva GIDC',
            city='Ahmedabad',
            state='Gujarat',
            status='approved',
        )
        self.press_pune = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_press,
            title='150T Hydraulic Press',
            description='Heavy duty metal forming machine',
            brand='HMT',
            model_number='HP-150',
            manufacturing_year=2019,
            condition='excellent',
            price=Decimal('850000.00'),
            location='Bhosari MIDC',
            city='Pune',
            state='Maharashtra',
            status='approved',
        )
        self.pending_cnc = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Pending CNC Router',
            description='Should never appear in search results',
            brand='LMW',
            model_number='LL99',
            manufacturing_year=2022,
            condition='new',
            price=Decimal('300000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='pending',
        )
        self.rejected_cnc = Machinery.objects.create(
            seller=self.seller,
            category=self.cat_cnc,
            title='Rejected CNC Drill',
            description='Should never appear',
            brand='Haas',
            model_number='DR-1',
            manufacturing_year=2018,
            condition='fair',
            price=Decimal('200000.00'),
            location='Vatva',
            city='Ahmedabad',
            state='Gujarat',
            status='rejected',
        )

    def test_search_by_title_brand_model_description_city_state(self):
        url = reverse('machinery_list')
        for query in ('smarturn', 'lmw', 'll20t-l5', 'fanuc', 'ahmedabad', 'gujarat'):
            resp = self.client.get(url, {'q': query})
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'LMW Smarturn CNC Lathe')
            self.assertNotContains(resp, '150T Hydraulic Press')
            self.assertNotContains(resp, 'Pending CNC Router')
            self.assertNotContains(resp, 'Rejected CNC Drill')
            self.assertEqual(resp.context['filter_values']['q'], query)

    def test_category_city_state_price_condition_and_combined_filters(self):
        url = reverse('machinery_list')

        # Category filter
        resp_cat = self.client.get(url, {'category': self.cat_press.slug})
        self.assertContains(resp_cat, '150T Hydraulic Press')
        self.assertNotContains(resp_cat, 'LMW Smarturn CNC Lathe')

        # City & State
        resp_loc = self.client.get(url, {'city': 'pune', 'state': 'maharashtra'})
        self.assertContains(resp_loc, '150T Hydraulic Press')
        self.assertNotContains(resp_loc, 'LMW Smarturn CNC Lathe')

        # Min & Max price
        resp_price = self.client.get(url, {'min_price': '400000', 'max_price': '500000'})
        self.assertContains(resp_price, 'LMW Smarturn CNC Lathe')
        self.assertNotContains(resp_price, '150T Hydraulic Press')

        # Condition (case-insensitive)
        resp_cond = self.client.get(url, {'condition': 'Good'})
        self.assertContains(resp_cond, 'LMW Smarturn CNC Lathe')
        self.assertNotContains(resp_cond, '150T Hydraulic Press')

        # Combined filters
        resp_all = self.client.get(
            url,
            {
                'q': 'cnc',
                'category': self.cat_cnc.slug,
                'city': 'ahmedabad',
                'state': 'gujarat',
                'min_price': '10000',
                'max_price': '500000',
                'condition': 'Good',
                'sort': 'price_low',
            },
        )
        self.assertEqual(resp_all.status_code, 200)
        self.assertEqual(resp_all.context['total_results'], 1)
        self.assertContains(resp_all, 'LMW Smarturn CNC Lathe')

    def test_sorting_and_invalid_sort_fallback(self):
        url = reverse('machinery_list')

        low_resp = self.client.get(url, {'sort': 'price_low'})
        titles_low = [m.title for m in low_resp.context['machines']]
        self.assertEqual(titles_low, ['LMW Smarturn CNC Lathe', '150T Hydraulic Press'])

        high_resp = self.client.get(url, {'sort': 'price_high'})
        titles_high = [m.title for m in high_resp.context['machines']]
        self.assertEqual(titles_high, ['150T Hydraulic Press', 'LMW Smarturn CNC Lathe'])

        oldest_resp = self.client.get(url, {'sort': 'oldest'})
        titles_oldest = [m.title for m in oldest_resp.context['machines']]
        self.assertEqual(titles_oldest, ['LMW Smarturn CNC Lathe', '150T Hydraulic Press'])

        # Arbitrary order_by injection attempt falls back safely to 'latest'
        bad_sort_resp = self.client.get(url, {'sort': 'seller__password'})
        self.assertEqual(bad_sort_resp.status_code, 200)
        self.assertEqual(bad_sort_resp.context['filter_values']['sort'], 'latest')

    def test_invalid_price_inputs_and_empty_state(self):
        url = reverse('machinery_list')

        bad_num = self.client.get(url, {'min_price': 'abc'})
        self.assertEqual(bad_num.status_code, 200)
        self.assertContains(bad_num, 'Minimum price must be a valid number.')

        neg_num = self.client.get(url, {'max_price': '-100'})
        self.assertEqual(neg_num.status_code, 200)
        self.assertContains(neg_num, 'Maximum price cannot be negative.')

        bad_range = self.client.get(url, {'min_price': '900000', 'max_price': '100000'})
        self.assertEqual(bad_range.status_code, 200)
        self.assertContains(bad_range, 'Minimum price cannot be greater than maximum price.')

        no_match = self.client.get(url, {'q': 'NonExistentMachineXYZ'})
        self.assertEqual(no_match.status_code, 200)
        self.assertContains(no_match, 'No Matching Machinery Found')
        self.assertContains(no_match, 'Clear All Filters')

    def test_pagination_preserves_filters_and_handles_invalid_page(self):
        for i in range(10):
            Machinery.objects.create(
                seller=self.seller,
                category=self.cat_cnc,
                title=f'Extra CNC Unit {i}',
                description='Batch CNC',
                brand='LMW',
                manufacturing_year=2021,
                condition='good',
                price=Decimal('500000.00') + i,
                location='Vatva',
                city='Ahmedabad',
                state='Gujarat',
                status='approved',
            )

        url = reverse('machinery_list')
        # 11 approved CNC machines total -> 9 on page 1, 2 on page 2
        page1 = self.client.get(url, {'category': self.cat_cnc.slug, 'sort': 'price_low', 'page': '1'})
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page1.context['total_results'], 11)
        self.assertEqual(len(page1.context['machines']), 9)
        self.assertContains(page1, 'Page 1 of 2')
        self.assertContains(page1, f'?page=2&category={self.cat_cnc.slug}&amp;sort=price_low')

        page2 = self.client.get(url, {'category': self.cat_cnc.slug, 'sort': 'price_low', 'page': '2'})
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context['machines']), 2)
        self.assertContains(page2, 'Page 2 of 2')

        # Invalid page handled gracefully
        bad_page = self.client.get(url, {'page': 'invalid'})
        self.assertEqual(bad_page.status_code, 200)
        self.assertEqual(bad_page.context['page_obj'].number, 1)
