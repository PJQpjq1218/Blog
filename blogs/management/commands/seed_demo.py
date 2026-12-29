import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from blogs.demo_content import DEMO_ACCOUNTS, DEMO_POSTS
from blogs.models import BlogPost


class Command(BaseCommand):
    help = "Create the idempotent local demo accounts and five sample posts."

    def handle(self, *args, **options):
        password = os.environ.get("BLOG_DEMO_PASSWORD", "BlogDemo!2026")
        User = get_user_model()
        users = {}
        for username, spec in DEMO_ACCOUNTS.items():
            user, created = User.objects.get_or_create(username=username)
            user.first_name = spec["first_name"]
            user.is_staff = spec["staff"]
            user.is_superuser = spec["superuser"]
            if created or not user.has_usable_password():
                user.set_password(password)
            user.save()
            users[username] = user
            state = "created" if created else "kept"
            self.stdout.write(f"  account {username}: {state}")

        for item in DEMO_POSTS:
            post, created = BlogPost.objects.get_or_create(
                title=item["title"],
                defaults={"text": item["text"], "owner": users[item["author"]]},
            )
            state = "created" if created else "kept"
            self.stdout.write(f"  post {post.title}: {state}")

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data ready. Local demo password is read from BLOG_DEMO_PASSWORD "
                "(default: BlogDemo!2026). Never use it in production."
            )
        )
