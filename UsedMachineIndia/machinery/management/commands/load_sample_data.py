from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand
from machinery.models import Machinery, MachineryCategory, MachineryImage
from sellers.models import SellerProfile

User = get_user_model()


class Command(BaseCommand):
    help = 'Load idempotent sample industrial categories, demo seller, and approved machinery listings.'

    def handle(self, *args, **options):
        categories_data = [
            ('CNC & Turning Machines', 'CNC lathes, VMC machining centers, and precision turning centers.'),
            ('Hydraulic & Power Presses', 'C-frame, H-frame hydraulic presses, and sheet-metal forming presses.'),
            ('Air Compressors & Utilities', 'Rotary screw compressors, dryers, and industrial air systems.'),
            ('Material Handling & Forklifts', 'Diesel and electric forklifts, stackers, and warehouse lifters.'),
            ('Generators & Power Backup', 'Silent DG sets and heavy-duty industrial power backup units.'),
            ('Packaging & Processing', 'Shrink tunnels, carton sealers, and automated packaging lines.'),
        ]

        category_map = {}
        for name, desc in categories_data:
            cat, _ = MachineryCategory.objects.get_or_create(
                name=name,
                defaults={'description': desc, 'is_active': True},
            )
            category_map[name] = cat

        demo_seller, created = User.objects.get_or_create(
            username='demo_seller',
            defaults={
                'email': 'demoseller@usedmachineindia.in',
                'first_name': 'Rajesh',
                'last_name': 'Patel',
                'phone_number': '+919876543210',
                'role': 'seller',
            },
        )
        if created:
            demo_seller.set_password('DemoSeller@2026!')
            demo_seller.save()

        SellerProfile.objects.get_or_create(
            user=demo_seller,
            defaults={
                'business_name': 'Patel Industrial Machinery Hub',
                'business_address': 'Plot 42, Phase II, GIDC Vatva',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'gst_number': '24ABCDE1234F1Z5',
                'business_description': 'Verified dealer in pre-owned CNC, press, and utility machinery across Gujarat & Maharashtra.',
            },
        )

        sample_machines = [
            {
                'title': 'Ace Micromatic VMC850 Machining Center',
                'category': 'CNC & Turning Machines',
                'brand': 'Ace Micromatic',
                'model_number': 'MCV-450 / VMC850',
                'manufacturing_year': 2018,
                'condition': 'excellent',
                'price': Decimal('2850000.00'),
                'negotiable': True,
                'location': 'Bhosari MIDC, Sector 7',
                'city': 'Pune',
                'state': 'Maharashtra',
                'description': 'Well-maintained vertical machining center with Siemens 828D controller, ready for live trial.',
                'specifications': 'Table: 1000x500 mm | Spindle: 8000 RPM | ATC: 20 Tools | Controller: Siemens 828D',
            },
            {
                'title': 'LMW Smarturn CNC Turning Lathe',
                'category': 'CNC & Turning Machines',
                'brand': 'LMW',
                'model_number': 'LL20T-L5',
                'manufacturing_year': 2019,
                'condition': 'good',
                'price': Decimal('1250000.00'),
                'negotiable': True,
                'location': 'GIDC Vatva, Phase II',
                'city': 'Ahmedabad',
                'state': 'Gujarat',
                'description': 'Production-ready slant-bed CNC turning center with Fanuc 0i-TF control.',
                'specifications': 'Max Turning Dia: 320 mm | Chuck: 200 mm | Controller: Fanuc 0i-TF',
            },
            {
                'title': '150 Ton H-Frame Hydraulic Press',
                'category': 'Hydraulic & Power Presses',
                'brand': 'HMT / Custom',
                'model_number': 'HP-150T',
                'manufacturing_year': 2018,
                'condition': 'good',
                'price': Decimal('680000.00'),
                'negotiable': False,
                'location': 'Metoda GIDC',
                'city': 'Rajkot',
                'state': 'Gujarat',
                'description': 'Heavy-duty H-frame hydraulic press suitable for deep drawing and sheet metal forming.',
                'specifications': 'Capacity: 150 Ton | Bed Size: 900x750 mm | Stroke: 450 mm | Motor: 15 HP',
            },
            {
                'title': 'Atlas Copco GA 37kW Screw Air Compressor',
                'category': 'Air Compressors & Utilities',
                'brand': 'Atlas Copco',
                'model_number': 'GA-37',
                'manufacturing_year': 2020,
                'condition': 'excellent',
                'price': Decimal('440000.00'),
                'negotiable': True,
                'location': 'SIDCO Industrial Estate',
                'city': 'Coimbatore',
                'state': 'Tamil Nadu',
                'description': 'Low-hours rotary screw air compressor with Elektronikon controller and full service history.',
                'specifications': 'Power: 37 kW (50 HP) | Pressure: 7.5 bar | FAD: 215 CFM',
            },
            {
                'title': 'Toyota 3-Ton Heavy Duty Diesel Forklift',
                'category': 'Material Handling & Forklifts',
                'brand': 'Toyota',
                'model_number': '8FD30',
                'manufacturing_year': 2021,
                'condition': 'excellent',
                'price': Decimal('1150000.00'),
                'negotiable': False,
                'location': 'Focal Point',
                'city': 'Ludhiana',
                'state': 'Punjab',
                'description': 'Serviced 3-ton diesel forklift with 3-meter duplex mast and solid pneumatic tyres.',
                'specifications': 'Capacity: 3,000 kg | Lift Height: 3,000 mm | Fuel: Diesel',
            },
            {
                'title': 'Kirloskar 125 kVA Silent Diesel Generator',
                'category': 'Generators & Power Backup',
                'brand': 'Kirloskar',
                'model_number': 'KG1-125AS',
                'manufacturing_year': 2020,
                'condition': 'good',
                'price': Decimal('890000.00'),
                'negotiable': True,
                'location': 'Pandesara GIDC',
                'city': 'Surat',
                'state': 'Gujarat',
                'description': 'Acoustic-enclosed 125 kVA DG set with AMF panel, low running hours.',
                'specifications': 'Rating: 125 kVA / 100 kW | Phase: 3-Phase 415V | Fuel: Diesel',
            },
        ]

        image_map = {
            'Ace Micromatic VMC850 Machining Center': 'hero-factory.png',
            'LMW Smarturn CNC Turning Lathe': 'cnc-machine.png',
            '150 Ton H-Frame Hydraulic Press': 'hydraulic-press.png',
            'Atlas Copco GA 37kW Screw Air Compressor': 'air-compressor.png',
            'Toyota 3-Ton Heavy Duty Diesel Forklift': 'forklift.png',
            'Kirloskar 125 kVA Silent Diesel Generator': 'hero-factory.png',
        }
        static_images_dir = Path(settings.BASE_DIR) / 'static' / 'images'

        created_count = 0
        for item in sample_machines:
            machine, was_created = Machinery.objects.get_or_create(
                title=item['title'],
                seller=demo_seller,
                defaults={
                    'category': category_map[item['category']],
                    'brand': item['brand'],
                    'model_number': item['model_number'],
                    'manufacturing_year': item['manufacturing_year'],
                    'condition': item['condition'],
                    'price': item['price'],
                    'negotiable': item['negotiable'],
                    'location': item['location'],
                    'city': item['city'],
                    'state': item['state'],
                    'description': item['description'],
                    'specifications': item['specifications'],
                    'status': 'approved',
                },
            )
            if was_created:
                created_count += 1

            image_filename = image_map.get(item['title'])
            if image_filename and not machine.images.exists():
                image_path = static_images_dir / image_filename
                if image_path.exists():
                    with image_path.open('rb') as img_file:
                        machinery_image = MachineryImage(
                            machinery=machine,
                            alt_text=item['title'],
                        )
                        machinery_image.image.save(image_filename, File(img_file), save=True)

        self.stdout.write(
            self.style.SUCCESS(
                f'Sample data ready: {len(category_map)} categories, {created_count} new approved machinery listings created.'
            )
        )
