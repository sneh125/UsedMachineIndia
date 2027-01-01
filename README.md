# UsedMachineIndia

## Project Description

UsedMachineIndia is a full-stack B2B industrial marketplace platform for buying and selling pre-owned industrial machinery across India, built with Python (Django). It allows buyers to explore approved industrial equipment, filter listings by category, location, condition, and price range, view detailed specifications, and submit direct enquiries to sellers.

The platform includes dedicated role-based portals: a public marketplace and buyer portal to discover machinery and track enquiries; a seller portal for managing business profiles (including GST details), listing machinery with multiple images, and responding to buyer enquiries; and a custom admin management dashboard (`/management/dashboard/`) for reviewing and approving/rejecting listings, managing catalog categories, overseeing buyer and seller accounts, and tracking enquiries.

## Features

- **Machinery Catalog & Advanced Filtering** -- Browse approved industrial machinery by category, keyword, brand, model, city, state, condition (`New`, `Excellent`, `Good`, `Fair`), price range, and sort order with pagination and detailed specification pages.
- **Role-Based Authentication & Portals** -- Custom user model supporting Buyer, Seller, and Admin roles with dedicated registration, login, password change, and password reset workflows.
- **Seller Portal & Listing Management** -- Dedicated dashboard for sellers to manage their business profile (business name, address, GST number, logo), add/edit/delete machinery listings with multi-image uploads, and monitor approval status.
- **Buyer–Seller Enquiry System** -- Direct enquiry workflow allowing buyers to enquire about specific machines and sellers to respond with status tracking (`Pending`, `Responded`, `Closed`).
- **Dedicated Custom Admin Dashboard** -- Custom management dashboard (`/management/dashboard/`) for reviewing platform metrics, approving/rejecting (with rejection reasons) or marking machinery as sold, managing machinery categories, toggling buyer/seller account status, and overseeing all enquiries.
- **Contact & Informational Pages** -- Dedicated Home, About, How It Works, Seller Info, and Contact Us pages with database-backed contact message storage.
- **Automated Sample Data Seeder** -- Built-in idempotent Django management command (`python manage.py load_sample_data`) to populate industrial categories, a demo seller profile, and 6 approved sample machinery listings with images.

## Setup & Installation

### Windows

```powershell
# 1. Clone the repository
git clone https://github.com/sneh125/UsedMachineIndia.git
cd UsedMachineIndia/UsedMachineIndia

# 2. Setup
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python manage.py migrate

# Seed sample data (categories, demo seller, sample machinery listings)
python manage.py load_sample_data

# Create an admin superuser
python manage.py createsuperuser

# Start Django backend server
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

### macOS / Linux

```bash
# 1. Clone the repository
git clone https://github.com/sneh125/UsedMachineIndia.git
cd UsedMachineIndia/UsedMachineIndia

# 2. Setup
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python3 manage.py migrate

# Seed sample data (categories, demo seller, sample machinery listings)
python3 manage.py load_sample_data

# Create an admin superuser
python3 manage.py createsuperuser

# Start Django backend server
python3 manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

## Credentials

- **Demo Seller** (seeded by `load_sample_data`):
  - **Username:** `demo_seller`
  - **Email:** [demoseller@usedmachineindia.in](mailto:demoseller@usedmachineindia.in)
  - **Password:** `DemoSeller@2026!`
- **Admin:** Create using `python manage.py createsuperuser` (custom dashboard at `/management/dashboard/`, Django admin at `/admin/`).

## Screenshots

1. Home Page
2. Machinery Catalog & Detail Page
3. Login & Registration Page
4. Seller Dashboard
5. Admin Management Dashboard
