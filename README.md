# Interlinking Astrology and Finance (Django Web Application)
**Evaluating the Predictive Power of Birth Charts in Market Behavior**

17 December 2026 – 27 January 2027 (42-Day Research Project)

## Quick Start

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open **http://127.0.0.1:8000** in your browser.

### Demo Logins
- **Investor:** `investor` / `investor123`
- **Admin:** `admin` / `admin123`

## Architecture
- **2 User Roles:** Admin & Investor
- **Common Pages:** Home, Registration, Login, Forgot Password, About, Contact, Help/FAQ, Privacy Policy
- **Investor Dashboard:** 10 sections (Home, Profile, Birth Details, Birth Chart, Questionnaire, Behavioral Finance, Performance, Research Results, Reports, Settings & Consent)
- **Admin Dashboard:** 8 modules (Home, Investor Management, Birth Chart Analysis, Financial Market Analysis, Behavioral Analysis, Statistical Analysis, ML & Prediction, Research Results & Reports)
- **19 Database Tables:** Defined in `core/models.py`
