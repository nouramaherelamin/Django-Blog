<div align="center">

# Django Professional Blog

**A full-stack publishing platform built with Django 5.2, Bootstrap 5, and vanilla JavaScript — engineered with cache-backed queries, AJAX interactions, IP-based spam protection, and a responsive Light/Dark UI.**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2.5-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Default_DB-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

[Overview](#project-overview) • [Features](#key-features) • [Screenshots](#application-screenshots) • [Architecture](#architecture) • [Setup](#installation-and-setup) • [Testing](#testing) • [Author](#author--contact)

</div>

---

## Project Overview

**Django Professional Blog** is a full-stack content publishing web application built on Django's Model-View-Template (MVT) architecture. It combines a structured relational backend (posts, categories, authors, comments, and persistent likes) with a modern, responsive Bootstrap 5 frontend featuring a Light/Dark theme toggle, Grid/List layout switching, and AJAX-powered reader interactions.

Beyond basic CRUD content management through Django Admin, the application implements practical web engineering patterns including `select_related` / `prefetch_related` query optimization, cache-backed aggregations, atomic view counting with per-IP deduplication, and cache-based comment rate limiting.

---

## Problem Statement

Basic tutorial blog applications often stop at rendering raw database rows without addressing real-world publishing needs: duplicate page-refresh view counts, unthrottled comment spam, repeated database queries for sidebar widgets, and rigid static layouts.

This project addresses those gaps by providing a clean, maintainable Django publishing platform with:
- Structured content discovery (search, category filtering, sorting, author pages, and chronological archives).
- Abuse-resistant reader engagement (IP-deduplicated views, unique-per-IP persistent likes, and rate-limited comments).
- Fast, responsive reading UX (auto-generated Table of Contents, reading-time estimation, dark mode, and grid/list views).

---

## Key Features

| Area | Implemented Capabilities |
| :--- | :--- |
| **Content Management** | Django Admin interface for `Category`, `Post` (auto-populated slugs, date hierarchy, image uploads, published/featured flags), and `Comment` (bulk activate/deactivate moderation actions). |
| **Discovery & Navigation** | Full-text search across title, content, excerpt, and author username; category filtering; sorting (`newest`, `oldest`, `popular`, `title`); author profile pages; and year/month post archives. |
| **Reader Engagement** | Persistent AJAX like/unlike toggling (`Like` model with unique `(post, ip_address)` constraint), comment submission with per-IP rate limiting (3 comments/hour), and social sharing links. |
| **Reading Experience** | Reading-time and word-count calculation, automatic Table of Contents generation from post headings (`h1`–`h4`), previous/next post navigation, and category-aware related post recommendations. |
| **Performance & Caching** | `select_related` / `prefetch_related` query optimizations, atomic `F('views_count') + 1` updates, and cache-backed queries for featured posts, trending posts, categories, archives, and site statistics. |
| **Frontend UX** | Responsive Bootstrap 5 layout with custom CSS variables for Light/Dark mode (`localStorage`), Grid/List view toggle, scroll-reveal animations (`IntersectionObserver`), and animated hero statistics. |

---

## Application Screenshots

### Homepage — Full Layout (Hero, Featured Posts, Latest Posts & Sidebar)
![Homepage Full Layout](docs/screenshots/homepage-wide.png)
*Full desktop view of the homepage showing live site statistics (total views, published posts, categories), featured articles, category/sort controls, grid/list toggle, and the cached sidebar inclusion tag.*

### Homepage — Hero Section & Navigation
![Homepage Hero Section](docs/screenshots/homepage-hero.png)
*Sticky navigation bar with live search input, theme toggle, hero call-to-action buttons, and animated metric cards.*

> **Note on Additional Views:** All application routes (`/`, `/post/<slug>/`, `/explore/`, `/about/`, `/archive/`, `/contact/`, `/category/<id>/`, `/author/<username>/`, and AJAX endpoints) were verified locally with HTTP 200 responses. Additional live browser screenshots could not be captured in this environment because Chrome DevTools remote debugging was not active; existing verified homepage screenshots are preserved in `docs/screenshots/`.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.12+, Django 5.2.5, Django ORM, Django Cache Framework |
| **Database** | SQLite (default local database; Django ORM ready for PostgreSQL) |
| **Frontend** | HTML5, CSS3 (Custom Properties for Light/Dark theming), JavaScript (ES6+, Fetch API, IntersectionObserver), Bootstrap 5.3, Font Awesome 6.4 |
| **Media & Config** | Pillow 11.3.0 (`ImageField`), `python-dotenv` 1.0.1 |
| **Deployment Ready** | Gunicorn 26.2.0 (WSGI), WhiteNoise 6.12.0 (static file serving), `CSRF_TRUSTED_ORIGINS` configured for Vercel |

---

## Architecture

The application follows Django's MVT pattern with a reusable `show_sidebar` template inclusion tag and dedicated AJAX endpoints. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the complete technical specification, Entity-Relationship Diagram (ERD), and caching breakdown.

```mermaid
flowchart LR
    Client["Browser (Bootstrap 5 + Vanilla JS)"] -->|HTTP / AJAX| Router["URL Router (myproject/urls.py -> blog/urls.py)"]
    Router --> Views["Views (blog/views.py)"]
    Views --> Forms["CommentForm (blog/forms.py)"]
    Views --> Cache["Django Cache"]
    Views --> ORM["Django ORM (blog/models.py)"]
    ORM --> DB[("SQLite (db.sqlite3)")]
    Views --> Templates["Templates (templates/blog/*.html)"]
    Templates --> SidebarTag["show_sidebar Tag (blog_tags.py)"]
    SidebarTag --> Cache
    SidebarTag --> ORM
    Templates --> Client
```

---

## Core Technical Implementation

- **Relational Schema (`blog/models.py`)**: Models `Category`, `Post`, `Comment`, and `Like` linked to Django's built-in `User` model. `Post.save()` auto-generates excerpts when omitted, and `Like` enforces `unique_together = ('post', 'ip_address')`.
- **View Tracking & Spam Protection (`blog/views.py`)**: `post_detail` deduplicates view increments per client IP for 2 hours using `F('views_count') + 1` and limits comment submissions to 3 per IP per hour via Django's cache.
- **Reusable Sidebar Component (`blog/templatetags/blog_tags.py`)**: `show_sidebar` renders trending posts (7-day window ordered by active comments), categories with published counts, recent posts, and monthly archives with tiered cache TTLs (15 min to 12 hours).
- **Seed Data Automation**: Includes a custom management command (`python manage.py load_sample_data`) and an image assignment script (`scripts/assign_images.py`) that copies sample images from `assets/sample_images/` into `media/post_images/` and maps them by category.

---

## AJAX Endpoints Reference

All AJAX endpoints require the `X-Requested-With: XMLHttpRequest` header.

| Endpoint | Method | Parameters | JSON Response |
| :--- | :--- | :--- | :--- |
| `/ajax/like-post/<post_id>/` | `POST` | Path `post_id` + CSRF token | `{"success": true, "action": "liked" \| "unliked", "likes": <int>}` |
| `/ajax/search-suggestions/` | `GET` | Query `?q=<text>` (min 2 chars) | `{"suggestions": ["Post Title 1", ...]}` (up to 5 titles) |
| `/ajax/load-more-posts/` | `GET` | Query `?page=<int>&category=<id>` | `{"success": true, "posts": [...], "has_next": <bool>, "next_page": <int\|null>}` |

---

## My Role & Contributions

As the developer of this project, my engineering work covers the full stack:

- **Backend & Data Modeling**: Designed the relational schema (`Category`, `Post`, `Comment`, `Like`), configured Django Admin customizations (slug prepopulation, fieldsets, comment moderation actions), and implemented custom management commands for database seeding.
- **Views, Caching & Query Optimization**: Built all page views and JSON AJAX endpoints in `blog/views.py`, implementing `select_related` / `prefetch_related` optimizations, cache-backed aggregations, atomic view counting, and IP-based comment rate limiting.
- **Custom Template Tags & Frontend Engineering**: Developed the `show_sidebar` inclusion tag, structured template inheritance around `base.html`, authored the responsive Bootstrap 5 + custom CSS theme system (Light/Dark mode), and implemented client-side interactivity (Grid/List toggle, Table of Contents generator, scroll animations, and Fetch-based like toggling).
- **Testing & Documentation**: Implemented Django `TestCase` coverage for core views, search, comment submission, and AJAX liking, along with architecture and setup documentation.

---

## Project Structure

```text
Django-Blog-main/
├── assets/
│   └── sample_images/              # Sample cover images (P1–P21) for seeding posts
├── blog/                           # Core Django application
│   ├── management/commands/
│   │   └── load_sample_data.py     # Custom command to seed categories, admin, and posts
│   ├── migrations/                 # Database schema migrations
│   ├── templatetags/
│   │   └── blog_tags.py            # Cached show_sidebar inclusion tag
│   ├── admin.py                    # Admin panel configuration & bulk moderation actions
│   ├── apps.py                     # App configuration
│   ├── forms.py                    # CommentForm with Bootstrap 5 widgets
│   ├── models.py                   # Category, Post, Comment, and Like models
│   ├── tests.py                    # Django TestCase unit & integration tests
│   ├── urls.py                     # App URL routing (pages + AJAX endpoints)
│   └── views.py                    # Page views, filtering, pagination, and AJAX handlers
├── docs/
│   ├── screenshots/                # Verified application interface screenshots
│   └── ARCHITECTURE.md             # Detailed technical architecture & ERD
├── myproject/                      # Django project configuration
│   ├── asgi.py                     # ASGI entry point
│   ├── settings.py                 # Environment-driven Django settings
│   ├── urls.py                     # Root URL configuration & dev media routing
│   └── wsgi.py                     # WSGI entry point
├── scripts/
│   └── assign_images.py            # Utility script to copy & assign sample post images
├── static/
│   ├── css/style.css               # Custom styling & Light/Dark CSS variables
│   └── js/main.js                  # Theme toggle, animations, and grid/list view logic
├── templates/
│   ├── base.html                   # Shared layout (navbar, search, alerts, footer)
│   └── blog/                       # Page and sidebar templates
├── .env.example                    # Environment variable template
├── .gitignore                      # Ignored local/build/environment files
├── manage.py                       # Django CLI entry point
├── README.md                       # Project documentation
└── requirements.txt                # Pinned Python dependencies
```

---

## Installation and Setup

### Prerequisites
- Python 3.12+ (or compatible Python 3.10+ version supported by Django 5.2)
- `pip` and `venv`

### 1. Clone the Repository
```bash
git clone https://github.com/nouramaherelamin/django-blog.git
cd django-blog
```

### 2. Create and Activate a Virtual Environment
```bash
python -m venv .venv
```
- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **Windows (CMD):** `.venv\Scripts\activate.bat`
- **macOS / Linux:** `source .venv/bin/activate`

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy the template file and edit values as needed:
```bash
cp .env.example .env
```

| Variable | Description | Default Fallback |
| :--- | :--- | :--- |
| `SECRET_KEY` (or `DJANGO_SECRET_KEY`) | Django cryptographic signing key | Built-in dev fallback key |
| `DEBUG` | Enable/disable Django debug mode (`True` / `False`) | `True` |
| `ALLOWED_HOSTS` | Comma-separated list of permitted hostnames | `127.0.0.1,localhost,.vercel.app` |

### 5. Apply Database Migrations
```bash
python manage.py migrate
```

### 6. Load Sample Data & Assign Post Images (Optional)
Seed 4 categories, an admin user (`admin` / `admin123`), and 5 sample posts:
```bash
python manage.py load_sample_data
python scripts/assign_images.py
```

Or create your own superuser account:
```bash
python manage.py createsuperuser
```

---

## Usage Instructions

Start the local development server:
```bash
python manage.py runserver
```

- **Blog Frontend:** `http://127.0.0.1:8000/`
- **Django Admin Panel:** `http://127.0.0.1:8000/admin/`
- **Explore Page:** `http://127.0.0.1:8000/explore/`
- **Archive Page:** `http://127.0.0.1:8000/archive/`

---

## Testing

Run Django's system check and test suite:
```bash
python manage.py check
python manage.py test -v 2
```

The test suite in `blog/tests.py` verifies:
- Homepage rendering (`test_home_view`)
- Post detail rendering (`test_post_detail_view`)
- Category filtering view (`test_category_view`)
- Author profile view (`test_author_view`)
- Search query filtering (`test_search_functionality`)
- Comment form submission and persistence (`test_comment_submission`)
- AJAX post like toggling (`test_like_post_ajax`)

---

## Deployment Notes

`requirements.txt` includes `gunicorn` and `whitenoise` for production hosting. Before deploying to production:
1. Set `DEBUG=False`, a strong `SECRET_KEY`, and exact `ALLOWED_HOSTS` in `.env`.
2. Add `whitenoise.middleware.WhiteNoiseMiddleware` immediately after `SecurityMiddleware` in `myproject/settings.py` if serving static files directly from Gunicorn.
3. Run `python manage.py collectstatic` to collect static assets into `staticfiles/`.
4. Configure a production relational database (such as PostgreSQL) and a shared cache backend (such as Redis) instead of SQLite and local-memory cache.
5. Launch via WSGI: `gunicorn myproject.wsgi:application`.

---

## Limitations

- **Contact Form UI Only**: `templates/blog/contact.html` provides the frontend form layout without backend email delivery or persistence.
- **No Frontend User Registration**: Authors and posts are managed through Django Admin rather than public registration/author dashboards.
- **Local-Memory Cache**: Default caching (`LocMemCache`) resets on server restart and is not shared across multiple WSGI workers.
- **Trusted HTML Rendering**: `post_detail.html` renders `post.content|safe` assuming trusted admin authorship; untrusted user submissions would require HTML sanitization (e.g., `nh3` or `bleach`).

---

## Future Improvements

- Wire up backend handling (email/database persistence + CSRF-protected form) for the Contact page.
- Add `WhiteNoiseMiddleware` and `dj-database-url` / PostgreSQL configuration for one-step production deployment.
- Integrate a rich-text or Markdown editor (with HTML sanitization) in Django Admin.
- Expand automated test coverage to include archive views, comment rate limiting, view deduplication, and `search_suggestions` / `load_more_posts` AJAX endpoints.
- Add user registration, authentication, and frontend post authoring workflows.

---

## Author & Contact

<div align="center">

**Noura Maher Elamin**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/nouramaherelamin/)

[![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/nouramaherelamin)

</div>
