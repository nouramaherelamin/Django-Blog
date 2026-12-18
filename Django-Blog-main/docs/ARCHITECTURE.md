# System Architecture

This document describes the technical architecture, data model, request lifecycle, caching strategy, and frontend structure of the **Django Professional Blog** application, based directly on the repository implementation.

---

## 1. Architectural Overview

The application follows Django's **Model-View-Template (MVT)** architecture with server-side rendering, custom template inclusion tags, cache-backed aggregations, and targeted AJAX endpoints for interactive features.

```mermaid
flowchart LR
    Client["Browser (Bootstrap 5 + Vanilla JS)"] -->|HTTP GET / POST| URLs["URL Router (myproject/urls.py -> blog/urls.py)"]
    Client -->|AJAX / Fetch| URLs
    URLs --> Views["Views (blog/views.py)"]
    Views --> Forms["Forms (blog/forms.py)"]
    Views --> Cache["Django Cache (LocMemCache default)"]
    Views --> ORM["Django ORM (blog/models.py)"]
    ORM --> DB[("SQLite Database (db.sqlite3)")]
    Views --> Templates["Templates (templates/blog/*.html)"]
    Templates --> Tags["Inclusion Tag (blog/templatetags/blog_tags.py)"]
    Tags --> Cache
    Tags --> ORM
    Templates --> Client
    Static["Static & Media Files (static/, media/)"] --> Client
```

---

## 2. Module Responsibilities

| Module / Directory | Responsibility |
| :--- | :--- |
| `myproject/settings.py` | Environment-driven configuration via `python-dotenv`, static/media paths, middleware, template loaders, and SQLite database settings. |
| `myproject/urls.py` | Root URL routing mounting Django Admin (`/admin/`), the `blog` application (`/`), and development media/static serving when `DEBUG=True`. |
| `myproject/wsgi.py`, `asgi.py` | WSGI and ASGI application entry points for production servers (e.g., Gunicorn). |
| `blog/models.py` | Core domain models: `Category`, `Post`, `Comment`, and `Like`, plus automatic excerpt generation and canonical URL resolution. |
| `blog/views.py` | Page views (`home`, `post_detail`, `category_posts`, `author_posts`, `about`, `explore`, `contact`, `archive`, `archive_year`, `archive_month`) and AJAX endpoints (`like_post`, `search_suggestions`, `load_more_posts`). |
| `blog/forms.py` | `CommentForm` (`ModelForm`) with Bootstrap 5 form widget classes and placeholders. |
| `blog/admin.py` | Customized Django Admin registrations for `Category`, `Post` (with slug prepopulation, date hierarchy, and fieldsets), and `Comment` (with bulk moderation actions). |
| `blog/templatetags/blog_tags.py` | `show_sidebar` inclusion tag rendering cached trending posts, categories with published post counts, recent posts, and monthly archive links. |
| `blog/management/commands/load_sample_data.py` | Custom management command to seed sample categories, an admin user, and 5 initial blog posts. |
| `scripts/assign_images.py` | Utility script that copies sample images from `assets/sample_images/` to `media/post_images/` and assigns category-matched cover images to posts. |
| `templates/` | Base layout (`base.html`) and modular page/component templates under `templates/blog/`. |
| `static/` | Custom stylesheet (`css/style.css`) with Light/Dark CSS custom properties and client-side behavior (`js/main.js`). |

---

## 3. Data Model & Entity Relationships

```mermaid
erDiagram
    USER ||--o{ POST : "authors (blog_posts)"
    CATEGORY ||--o{ POST : "categorizes"
    POST ||--o{ COMMENT : "receives (comments)"
    POST ||--o{ LIKE : "receives (likes_set)"

    USER {
        int id PK
        string username
        string email
        string first_name
        string last_name
        datetime date_joined
    }

    CATEGORY {
        int id PK
        string name UK
        text description
        datetime created_date
    }

    POST {
        int id PK
        string title
        slug slug UK
        text content
        text excerpt
        int author_id FK
        int category_id FK
        string image
        datetime created_date
        datetime updated_date
        bool published
        bool featured
        int views_count
    }

    COMMENT {
        int id PK
        int post_id FK
        string name
        string email
        text content
        datetime created_date
        bool active
    }

    LIKE {
        int id PK
        int post_id FK
        string ip_address
        datetime created_date
    }
```

### Key Model Design Details
- **`Post.save()`**: Automatically generates a 250-character excerpt with trailing ellipsis when `excerpt` is left blank.
- **`Post.get_absolute_url()`**: Resolves SEO-friendly slug URLs via `reverse('blog:post_detail', args=[self.slug])`.
- **`Like.Meta.unique_together`**: Enforces one like per `(post, ip_address)` pair at the database level, enabling persistent toggle behavior without requiring reader login.
- **Query Optimization**: Views consistently apply `select_related('author', 'category')`, `prefetch_related('comments')`, and atomic `F('views_count') + 1` updates to avoid N+1 queries and race conditions.

---

## 4. Application Workflows

### 4.1 Post Detail, View Tracking & Comment Rate Limiting

```mermaid
sequenceDiagram
    participant U as Reader
    participant V as post_detail View
    participant C as Django Cache
    participant DB as SQLite DB

    U->>V: GET /post/<slug>/
    V->>DB: Fetch published Post + author + category + active comments
    V->>C: Check viewed_post_<id>_<ip>
    alt Not recently viewed
        V->>DB: UPDATE views_count = F('views_count') + 1
        V->>C: Set view key (TTL: 2 hours)
    end
    V-->>U: Render post_detail.html (reading time, related posts, prev/next)

    U->>V: POST /post/<slug>/ (CommentForm)
    V->>C: Check comments_<ip> count
    alt Count >= 3 within 1 hour
        V-->>U: Flash rate-limit error message
    else Under limit & form valid
        V->>DB: INSERT Comment
        V->>C: Increment comments_<ip> (TTL: 1 hour)
        V-->>U: 302 Redirect to post_detail with success message
    end
```

### 4.2 AJAX Endpoints

| Endpoint | Method | Header Requirement | Behavior |
| :--- | :--- | :--- | :--- |
| `/ajax/like-post/<post_id>/` | `POST` | `X-Requested-With: XMLHttpRequest` + CSRF token | Toggles a `Like` record for the client IP and returns JSON `{success, action, likes}`. |
| `/ajax/search-suggestions/` | `GET` | `X-Requested-With: XMLHttpRequest` | Accepts `?q=` (min 2 chars) and returns up to 5 matching published post titles as JSON `{suggestions}`. |
| `/ajax/load-more-posts/` | `GET` | `X-Requested-With: XMLHttpRequest` | Accepts `?page=` and optional `?category=` and returns paginated post JSON `{success, posts, has_next, next_page}`. |

---

## 5. Caching Strategy

Django's default cache framework is used to reduce repeated aggregation queries across views and the sidebar inclusion tag:

| Cache Key | Scope | TTL |
| :--- | :--- | :--- |
| `featured_posts` | Top 3 featured published posts | 15 minutes |
| `sidebar_recent_posts` | 5 most recent published posts for sidebar | 15 minutes |
| `categories_with_counts` | Active categories annotated with published post counts | 30 minutes |
| `trending_posts` | Top 5 posts from the last 7 days ordered by active comments | 1 hour |
| `site_stats` | Aggregate counts of posts, categories, comments, and views | 1 hour |
| `viewed_post_<id>_<ip>` | Per-IP post view deduplication flag | 2 hours |
| `comments_<ip>` | Per-IP comment submission counter (max 3/hour) | 1 hour |
| `sidebar_archives` | Distinct year/month archive dates | 12 hours |

---

## 6. Frontend Architecture

- **Template Inheritance**: All pages extend `templates/base.html`, which provides the sticky navigation bar, search bar, dark-mode toggle button, Bootstrap 5 toast/alert messages container, and footer.
- **Reusable Sidebar**: `blog_tags.show_sidebar` renders `templates/blog/sidebar.html` across `home.html` and `post_detail.html`.
- **Theming**: `static/css/style.css` defines semantic CSS custom properties (`--bg-main`, `--bg-card`, `--text-main`, `--primary-color`, etc.) switched via `[data-theme="dark"]` on `<html>` and persisted in `localStorage`.
- **Client-Side Enhancements (`static/js/main.js` & `post_detail.html`)**:
  - Light/Dark theme persistence (`localStorage`).
  - Grid/List view toggle on the homepage (`localStorage`).
  - `IntersectionObserver` scroll-reveal animations and hero stat counter animations.
  - Dynamic Table of Contents generation from post headings (`h1`–`h4`) on post detail pages.
  - Fetch-based AJAX like toggling with CSRF protection.

---

## 7. Security & Deployment Considerations

- **Environment Variables**: `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` are loaded from `.env` via `python-dotenv`.
- **CSRF & XSS**: Django CSRF middleware protects form submissions and AJAX `POST` requests; `CSRF_TRUSTED_ORIGINS` is preconfigured for `https://*.vercel.app`.
- **Production Dependencies**: `gunicorn` and `whitenoise` are included in `requirements.txt` for production WSGI hosting and static asset serving.
- **Known Architectural Constraints**:
  - `post_detail.html` renders `post.content|safe` to allow rich HTML content created by trusted admins; untrusted user-authored posts would require HTML sanitization.
  - Default caching uses Django's in-memory cache (`LocMemCache`), which is process-local and should be replaced with Redis or Memcached in multi-worker production deployments.
  - `WhiteNoiseMiddleware` is not yet added to `MIDDLEWARE` in `settings.py` and should be enabled when deploying behind Gunicorn without a dedicated static file server.
