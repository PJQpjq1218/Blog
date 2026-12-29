from datetime import timedelta
from io import StringIO
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import BlogPostForm
from .models import BlogPost

User = get_user_model()
FAST_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class BlogPostModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="lin", password="LinPass!2026")

    def test_str_returns_title(self):
        post = BlogPost.objects.create(title="第一篇文章", text="这是一段足够长的正文。", owner=self.author)
        self.assertEqual(str(post), "第一篇文章")

    def test_get_absolute_url_points_to_detail(self):
        post = BlogPost.objects.create(title="第一篇文章", text="这是一段足够长的正文。", owner=self.author)
        self.assertEqual(post.get_absolute_url(), f"/posts/{post.pk}/")

    def test_post_belongs_to_one_user_and_is_deleted_with_that_user(self):
        post = BlogPost.objects.create(title="署名的文章", text="每篇文章都必须有作者。", owner=self.author)
        self.assertEqual(post.owner, self.author)
        self.assertIn(post, self.author.blog_posts.all())
        post_pk = post.pk
        self.author.delete()
        self.assertFalse(BlogPost.objects.filter(pk=post_pk).exists())

    def test_form_only_exposes_title_and_text(self):
        self.assertEqual(list(BlogPostForm().fields), ["title", "text"])


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class PublicReadingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lin = User.objects.create_user(username="lin", first_name="林晓", password="LinPass!2026")
        cls.chen = User.objects.create_user(username="chen", password="ChenPass!2026")
        now = timezone.now()
        cls.middle = BlogPost.objects.create(title="中间发布的文章", text="中间的文章正文。", owner=cls.lin)
        cls.newest = BlogPost.objects.create(title="最后发布的文章", text="最后的文章正文。", owner=cls.chen)
        cls.oldest = BlogPost.objects.create(title="最早发布的文章", text="最早的文章正文。", owner=cls.lin)
        BlogPost.objects.filter(pk=cls.oldest.pk).update(date_added=now - timedelta(days=2))
        BlogPost.objects.filter(pk=cls.middle.pk).update(date_added=now - timedelta(days=1))
        BlogPost.objects.filter(pk=cls.newest.pk).update(date_added=now)

    def test_home_page_is_public_and_lists_every_post(self):
        response = self.client.get(reverse("blogs:post_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blogs/post_list.html")
        self.assertEqual(response.context["posts"].count(), 3)
        for title in ("最早发布的文章", "中间发布的文章", "最后发布的文章"):
            self.assertContains(response, title)

    def test_home_page_orders_posts_from_oldest_to_newest(self):
        response = self.client.get(reverse("blogs:post_list"))
        self.assertEqual(
            [post.title for post in response.context["posts"]],
            ["最早发布的文章", "中间发布的文章", "最后发布的文章"],
        )

    def test_equal_timestamps_are_ordered_by_primary_key(self):
        moment = timezone.now()
        BlogPost.objects.update(date_added=moment)
        response = self.client.get(reverse("blogs:post_list"))
        self.assertEqual(
            [post.pk for post in response.context["posts"]],
            sorted([self.oldest.pk, self.middle.pk, self.newest.pk]),
        )

    def test_post_detail_is_public_and_shows_author(self):
        response = self.client.get(reverse("blogs:post_detail", args=[self.middle.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "中间发布的文章")
        self.assertContains(response, "中间的文章正文。")
        self.assertContains(response, "林晓")
        self.assertNotContains(response, "编辑本文")

    def test_missing_post_returns_404(self):
        response = self.client.get(reverse("blogs:post_detail", args=[999999]))
        self.assertEqual(response.status_code, 404)


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class RegistrationAndSessionTests(TestCase):
    def test_register_page_is_public(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/register.html")

    def test_register_creates_hashed_user_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "new_writer",
                "password1": "S3cure-Blog-2026!",
                "password2": "S3cure-Blog-2026!",
            },
        )
        self.assertRedirects(response, reverse("blogs:post_list"))
        user = User.objects.get(username="new_writer")
        self.assertTrue(user.check_password("S3cure-Blog-2026!"))
        self.assertNotEqual(user.password, "S3cure-Blog-2026!")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "mismatch_user",
                "password1": "S3cure-Blog-2026!",
                "password2": "Different-Blog-2026!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="mismatch_user").exists())
        self.assertContains(response, "两个密码不一致")

    def test_login_respects_next_and_logout_requires_post(self):
        user = User.objects.create_user(username="lin", password="LinPass!2026")
        response = self.client.post(
            reverse("login"),
            {
                "username": "lin",
                "password": "LinPass!2026",
                "next": reverse("blogs:post_create"),
            },
        )
        self.assertRedirects(response, reverse("blogs:post_create"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("blogs:post_list"))
        self.assertNotIn("_auth_user_id", self.client.session)


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class ProtectedWritingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lin = User.objects.create_user(username="lin", password="LinPass!2026")
        cls.chen = User.objects.create_user(username="chen", password="ChenPass!2026")
        cls.original = BlogPost.objects.create(
            title="林晓的原始文章",
            text="这是林晓写下的原始正文，只应由林晓本人修改。",
            owner=cls.lin,
        )

    def assert_login_required(self, response, next_path):
        self.assertEqual(response.status_code, 302)
        parsed = urlparse(response.url)
        self.assertEqual(parsed.path, reverse("login"))
        self.assertEqual(parse_qs(parsed.query)["next"], [next_path])

    def test_anonymous_get_create_redirects_to_login(self):
        response = self.client.get(reverse("blogs:post_create"))
        self.assert_login_required(response, reverse("blogs:post_create"))

    def test_anonymous_post_create_redirects_and_creates_nothing(self):
        response = self.client.post(reverse("blogs:post_create"), {"title": "访客的文章", "text": "访客不应该能够发布这篇文章。"})
        self.assert_login_required(response, reverse("blogs:post_create"))
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_authenticated_user_can_open_create_form(self):
        self.client.force_login(self.lin)
        response = self.client.get(reverse("blogs:post_create"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blogs/post_form.html")
        self.assertContains(response, "发布新文章")

    def test_create_sets_owner_from_session_and_ignores_forged_owner(self):
        self.client.force_login(self.lin)
        response = self.client.post(
            reverse("blogs:post_create"),
            {
                "title": "一篇新文章",
                "text": "这是当前登录用户发布的一篇新文章，作者应来自会话。",
                "owner": self.chen.pk,
            },
        )
        created = BlogPost.objects.exclude(pk=self.original.pk).get()
        self.assertRedirects(response, reverse("blogs:post_detail", args=[created.pk]))
        self.assertEqual(created.owner, self.lin)
        self.assertIsNotNone(created.date_added)

    def test_invalid_new_post_is_not_saved(self):
        self.client.force_login(self.lin)
        response = self.client.post(reverse("blogs:post_create"), {"title": "短", "text": "太短"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertTrue(response.context["form"].errors)

    def test_anonymous_get_edit_redirects_to_login(self):
        response = self.client.get(reverse("blogs:post_edit", args=[self.original.pk]))
        self.assert_login_required(response, reverse("blogs:post_edit", args=[self.original.pk]))

    def test_anonymous_post_edit_redirects_and_preserves_post(self):
        response = self.client.post(
            reverse("blogs:post_edit", args=[self.original.pk]),
            {"title": "被匿名者篡改", "text": "匿名请求不应该改变数据库中的原文。"},
        )
        self.assert_login_required(response, reverse("blogs:post_edit", args=[self.original.pk]))
        self.original.refresh_from_db()
        self.assertEqual(self.original.title, "林晓的原始文章")

    def test_owner_can_open_prefilled_edit_form(self):
        self.client.force_login(self.lin)
        response = self.client.get(reverse("blogs:post_edit", args=[self.original.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "编辑文章")
        self.assertContains(response, "林晓的原始文章")

    def test_owner_can_update_post_without_changing_author_or_date(self):
        self.client.force_login(self.lin)
        original_date = BlogPost.objects.get(pk=self.original.pk).date_added
        response = self.client.post(
            reverse("blogs:post_edit", args=[self.original.pk]),
            {"title": "修订后的标题", "text": "这是作者本人认真修订后的文章正文，其他信息应保持不变。"},
        )
        self.assertRedirects(response, reverse("blogs:post_detail", args=[self.original.pk]))
        self.original.refresh_from_db()
        self.assertEqual(self.original.title, "修订后的标题")
        self.assertIn("认真修订后的文章正文", self.original.text)
        self.assertEqual(self.original.owner, self.lin)
        self.assertEqual(self.original.date_added, original_date)

    def test_other_user_cannot_open_someone_elses_edit_form(self):
        self.client.force_login(self.chen)
        response = self.client.get(reverse("blogs:post_edit", args=[self.original.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, "林晓的原始文章", status_code=404)

    def test_other_user_post_with_valid_form_data_returns_404_before_update(self):
        self.client.force_login(self.chen)
        response = self.client.post(
            reverse("blogs:post_edit", args=[self.original.pk]),
            {"title": "陈墨的越权标题", "text": "陈墨试图用合法格式的表单覆盖林晓的文章，这必须被拒绝。"},
        )
        self.assertEqual(response.status_code, 404)
        self.original.refresh_from_db()
        self.assertEqual(self.original.title, "林晓的原始文章")
        self.assertEqual(self.original.owner, self.lin)

    def test_other_user_post_with_invalid_data_still_returns_404(self):
        self.client.force_login(self.chen)
        response = self.client.post(reverse("blogs:post_edit", args=[self.original.pk]), {"title": "x", "text": "y"})
        self.assertEqual(response.status_code, 404)
        self.original.refresh_from_db()
        self.assertEqual(self.original.title, "林晓的原始文章")

    def test_other_user_can_read_post_but_sees_no_edit_link(self):
        self.client.force_login(self.chen)
        detail = reverse("blogs:post_detail", args=[self.original.pk])
        response = self.client.get(detail)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "林晓的原始文章")
        self.assertNotContains(response, "编辑本文")
        self.assertNotContains(response, reverse("blogs:post_edit", args=[self.original.pk]))


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class AdminWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="AdminPass!2026",
        )

    def test_superuser_can_open_admin_post_changelist(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin:blogs_blogpost_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "博客文章")

    def test_admin_add_form_defaults_owner_and_creates_post(self):
        self.client.force_login(self.admin)
        add_url = reverse("admin:blogs_blogpost_add")
        page = self.client.get(add_url)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(str(page.context["adminform"].form.fields["owner"].initial), "admin")
        response = self.client.post(
            add_url,
            {
                "title": "从后台发布的短文",
                "text": "管理员通过 Django admin 发布的第一篇短文。",
                "owner": self.admin.pk,
            },
        )
        self.assertRedirects(response, reverse("admin:blogs_blogpost_changelist"))
        post = BlogPost.objects.get(title="从后台发布的短文")
        self.assertEqual(post.owner, self.admin)

    def test_non_staff_user_cannot_open_admin(self):
        user = User.objects.create_user(username="lin", password="LinPass!2026")
        self.client.force_login(user)
        response = self.client.get(reverse("admin:blogs_blogpost_changelist"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class SeedDemoCommandTests(TestCase):
    def test_seed_demo_is_idempotent_and_creates_expected_rows(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(BlogPost.objects.count(), 5)
        admin = User.objects.get(username="佳琦")
        self.assertTrue(admin.is_superuser and admin.is_staff)
        self.assertTrue(admin.check_password("BlogDemo!2026"))
        self.assertEqual(BlogPost.objects.filter(owner=admin).count(), 3)
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(BlogPost.objects.count(), 5)
