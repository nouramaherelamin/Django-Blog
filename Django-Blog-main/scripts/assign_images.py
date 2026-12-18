"""Assign sample cover images from assets/sample_images/ to existing blog posts."""

import os
import random
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')

import django

django.setup()

from django.conf import settings
from blog.models import Post

SAMPLE_IMAGES_DIR = BASE_DIR / 'assets' / 'sample_images'
POST_IMAGES_DIR = Path(settings.MEDIA_ROOT) / 'post_images'

IMAGES = [
    'P1.jpg', 'P2.jpg', 'P3.jpg', 'P4.jpg', 'P5.jpg',
    'P6.jpg', 'P7.jpg', 'P8.jpg', 'P9.jpg', 'P10.png',
]

CATEGORY_IMAGE_MAP = {
    'Technology': ['P1.jpg', 'P4.jpg'],
    'Django': ['P1.jpg', 'P4.jpg'],
    'Travel': ['P2.jpg', 'P6.jpg', 'P9.jpg'],
    'Food': ['P3.jpg', 'P7.jpg'],
    'Lifestyle': ['P5.jpg', 'P8.jpg', 'P10.png'],
}


def ensure_media_images():
    """Copy sample images into MEDIA_ROOT/post_images if not already present."""
    POST_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    for image_name in IMAGES:
        src = SAMPLE_IMAGES_DIR / image_name
        dst = POST_IMAGES_DIR / image_name
        if src.exists() and not dst.exists():
            shutil.copy2(src, dst)


def assign_post_images():
    ensure_media_images()
    posts = Post.objects.select_related('category').all()
    for post in posts:
        if post.category and post.category.name in CATEGORY_IMAGE_MAP:
            image_name = random.choice(CATEGORY_IMAGE_MAP[post.category.name])
        else:
            image_name = random.choice(IMAGES)

        post.image = f'post_images/{image_name}'
        post.save(update_fields=['image'])
        print(f'Assigned {image_name} to "{post.title}"')

    print('Done assigning images.')


if __name__ == '__main__':
    assign_post_images()
