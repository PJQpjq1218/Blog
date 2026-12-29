"""Drive a real logged-in browser through the Blog assignment workflow.

Run only against a fresh local database with the development server running.
Credentials are supplied through environment variables and never written to
the evidence files. Screenshots and status observations go to docs/.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Blog.settings")
# This is a short-lived local evidence script: Playwright's sync driver keeps an
# event loop active while the final lines read back the resulting SQLite rows.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import django

django.setup()

from playwright.sync_api import Page, sync_playwright

from blogs.demo_content import DEMO_POSTS

BASE_URL = os.environ.get("BLOG_EVIDENCE_URL", "http://127.0.0.1:8765").rstrip("/")
EDGE = os.environ.get("BLOG_BROWSER_EXE", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
SHOTS = ROOT / "docs" / "screenshots"
EVIDENCE = ROOT / "docs" / "evidence"
VIEWPORT = {"width": 1440, "height": 1000}
DSF = 1.25

ADMIN_USER = os.environ.get("BLOG_EVIDENCE_ADMIN", "佳琦")
ADMIN_PASSWORD = os.environ["BLOG_EVIDENCE_ADMIN_PASSWORD"]
LIN_PASSWORD = os.environ["BLOG_EVIDENCE_LIN_PASSWORD"]
CHEN_PASSWORD = os.environ["BLOG_EVIDENCE_CHEN_PASSWORD"]

REVISED_TITLE = "在图书馆靠窗的位置（修订版）"
REVISED_ADDITION = "\n\n修订附记：写下这些文字很久以后，我又去了那个位置。树影移动得很慢，而我知道，有些安静的片刻会一直留在人的心里。"


def shot(page: Page, name: str, *, full_page: bool = False) -> None:
    page.screenshot(path=str(SHOTS / name), full_page=full_page, animations="disabled")


def assert_status(response, expected: int, label: str) -> None:
    if response.status != expected:
        raise AssertionError(f"{label}: expected HTTP {expected}, got {response.status} for {response.url}")


def browser_context(browser, **overrides):
    options = {
        "base_url": BASE_URL,
        "viewport": VIEWPORT,
        "device_scale_factor": DSF,
        "locale": "zh-CN",
        "timezone_id": "Asia/Shanghai",
        "color_scheme": "light",
        "reduced_motion": "reduce",
    }
    options.update(overrides)
    return browser.new_context(**options)


def register(context, username: str, password: str):
    page = context.new_page()
    response = page.goto("/accounts/register/", wait_until="networkidle")
    assert_status(response, 200, "registration form")
    page.fill("#id_username", username)
    page.fill("#id_password1", password)
    page.fill("#id_password2", password)
    page.locator(".auth-card button[type=submit]").click()
    page.wait_for_url(BASE_URL + "/")
    page.wait_for_load_state("networkidle")
    if "注册成功" not in page.locator("main").inner_text():
        # The success message lives just above <main>, so check the banner explicitly.
        if "注册成功" not in page.locator(".flash-stack").inner_text():
            raise AssertionError("registration success message was not shown")
    return page


def create_post(page: Page, title: str, text: str, *, capture: str | None = None):
    response = page.goto("/posts/new/", wait_until="networkidle")
    assert_status(response, 200, "new post form")
    page.fill("#id_title", title)
    page.fill("#id_text", text)
    if capture:
        shot(page, capture)
    page.locator(".editor-card button[type=submit]").click()
    page.wait_for_url("**/posts/*/")
    page.wait_for_load_state("networkidle")
    return page.url


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    observations: dict = {
        "captured_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
        "base_url": BASE_URL,
        "viewport": VIEWPORT,
        "device_scale_factor": DSF,
        "browser": "Microsoft Edge (headless) via Playwright",
        "steps": {},
    }

    by_title = {post["title"]: post for post in DEMO_POSTS}

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=EDGE,
            headless=True,
            args=["--disable-gpu", "--hide-scrollbars"],
        )

        # 1. Superuser signs in through the real Django admin login page.
        admin_context = browser_context(browser)
        admin_page = admin_context.new_page()
        response = admin_page.goto("/admin/login/?next=/admin/", wait_until="networkidle")
        assert_status(response, 200, "admin login page")
        admin_page.fill("#id_username", ADMIN_USER)
        admin_page.fill("#id_password", ADMIN_PASSWORD)
        admin_page.locator("input[type=submit]").click()
        admin_page.wait_for_url("**/admin/")
        admin_page.wait_for_load_state("networkidle")
        observations["steps"]["admin_login"] = {"status": 200, "landed_on": "/admin/"}

        # 2. First post is written and published through the admin add form.
        first = DEMO_POSTS[0]
        response = admin_page.goto("/admin/blogs/blogpost/add/", wait_until="networkidle")
        assert_status(response, 200, "admin add form")
        default_owner = admin_page.locator("#id_owner").input_value()
        if not default_owner:
            raise AssertionError("admin add form did not preselect the signed-in owner")
        admin_page.fill("#id_title", first["title"])
        admin_page.fill("#id_text", first["text"])
        admin_page.locator('input[name="_save"]').click()
        admin_page.wait_for_url("**/admin/blogs/blogpost/")
        admin_page.wait_for_load_state("networkidle")
        observations["steps"]["admin_post_1"] = {
            "title": first["title"],
            "created_via": "/admin/blogs/blogpost/add/",
            "default_owner_preselected": True,
            "saved": first["title"] in admin_page.locator("#result_list").inner_text(),
        }

        # 3. A brand-new reader registers through the public form and becomes 林晓.
        lin_context = browser_context(browser)
        lin_page = register(lin_context, "林晓", LIN_PASSWORD)
        shot(lin_page, "03-registration-success.png")
        lin_info = by_title[DEMO_POSTS[1]["title"]]
        lin_url = create_post(lin_page, lin_info["title"], lin_info["text"], capture="04-writing-desk.png")
        observations["steps"]["reader_registration"] = {
            "username": "林晓",
            "new_post_url": lin_url,
            "published_by_form": True,
        }
        lin_post_id = int(lin_url.rstrip("/").split("/")[-1])
        shot(lin_page, "05-owner-post-detail.png")

        # 4. A second reader registers and publishes a post of their own.
        chen_context = browser_context(browser)
        chen_page = register(chen_context, "陈墨", CHEN_PASSWORD)
        chen_info = by_title[DEMO_POSTS[2]["title"]]
        chen_url = create_post(chen_page, chen_info["title"], chen_info["text"])
        observations["steps"]["second_reader"] = {
            "username": "陈墨",
            "new_post_url": chen_url,
            "published_by_form": True,
        }

        # 5. The superuser adds two more posts in admin: a couple plus one extra essay.
        for index in (3, 4):
            item = DEMO_POSTS[index]
            response = admin_page.goto("/admin/blogs/blogpost/add/", wait_until="networkidle")
            assert_status(response, 200, f"admin add form {index + 1}")
            admin_page.fill("#id_title", item["title"])
            admin_page.fill("#id_text", item["text"])
            admin_page.locator('input[name="_save"]').click()
            admin_page.wait_for_url("**/admin/blogs/blogpost/")
            admin_page.wait_for_load_state("networkidle")
            observations["steps"][f"admin_post_{index + 1}"] = {
                "title": item["title"],
                "created_via": "/admin/blogs/blogpost/add/",
                "saved": item["title"] in admin_page.locator("#result_list").inner_text(),
            }

        # 6. 林晓 edits her own post using the authenticated edit form.
        lin_page.goto(lin_url, wait_until="networkidle")
        lin_page.get_by_role("link", name="编辑本文").click()
        lin_page.wait_for_url("**/edit/")
        lin_page.wait_for_load_state("networkidle")
        before_title = lin_page.locator("#id_title").input_value()
        before_text = lin_page.locator("#id_text").input_value()
        shot(lin_page, "06-edit-prefilled.png")
        lin_page.fill("#id_title", REVISED_TITLE)
        lin_page.fill("#id_text", before_text + REVISED_ADDITION)
        shot(lin_page, "07-edit-modified.png")
        lin_page.locator(".editor-card button[type=submit]").click()
        lin_page.wait_for_url(f"**/posts/{lin_post_id}/")
        lin_page.wait_for_load_state("networkidle")
        if REVISED_TITLE not in lin_page.locator("h1").inner_text():
            raise AssertionError("owner edit did not appear on the detail page")
        success_text = lin_page.locator(".flash-stack").inner_text()
        if "修改已保存" not in success_text:
            raise AssertionError("edit success message was not shown")
        shot(lin_page, "08-edit-success.png")
        observations["steps"]["owner_edit"] = {
            "username": "林晓",
            "prefilled_title": before_title == lin_info["title"],
            "prefilled_text": before_text == lin_info["text"],
            "title_before": lin_info["title"],
            "title_after": REVISED_TITLE,
            "saved": True,
            "flash": "修改已保存。",
        }

        # 7. 陈墨 tries to edit 林晓's article, first by GET and then by a real CSRF POST.
        chen_page.goto("/", wait_until="networkidle")
        csrf_token = chen_page.locator('input[name="csrfmiddlewaretoken"]').first.get_attribute("value")
        edit_url = f"{BASE_URL}/posts/{lin_post_id}/edit/"
        forbidden_get = chen_context.request.get(edit_url, max_redirects=0)
        forbidden_post = chen_context.request.post(
            edit_url,
            form={
                "csrfmiddlewaretoken": csrf_token,
                "title": "陈墨的越权修改",
                "text": "这条请求携带了合法会话与 CSRF 令牌，但目标文章不属于陈墨，应该返回 404。",
            },
            headers={"Referer": f"{BASE_URL}/posts/{lin_post_id}/"},
            max_redirects=0,
        )
        if forbidden_get.status != 404 or forbidden_post.status != 404:
            raise AssertionError(
                f"ownership check failed: GET {forbidden_get.status}, POST {forbidden_post.status}"
            )
        observations["steps"]["cross_user_edit_attempt"] = {
            "actor": "陈墨",
            "target_title": REVISED_TITLE,
            "get_status": forbidden_get.status,
            "post_status": forbidden_post.status,
            "updated": False,
        }

        # 8. Final public timeline is captured as an anonymous visitor.
        guest_context = browser_context(browser)
        guest_page = guest_context.new_page()
        response = guest_page.goto("/", wait_until="networkidle")
        assert_status(response, 200, "public home page")
        titles = [text.strip() for text in guest_page.locator(".post-item h3 a").all_inner_texts()]
        expected_titles = [
            DEMO_POSTS[0]["title"],
            DEMO_POSTS[1]["title"],
            DEMO_POSTS[2]["title"],
            DEMO_POSTS[3]["title"],
            DEMO_POSTS[4]["title"],
        ]
        expected_titles[1] = REVISED_TITLE
        if titles != expected_titles:
            raise AssertionError(f"unexpected chronological order: {titles}")
        observations["steps"]["public_home"] = {
            "anonymous_status": 200,
            "post_count": len(titles),
            "titles_in_display_order_oldest_first": titles,
            "revised_title_publicly_visible": REVISED_TITLE in guest_page.locator("#timeline").inner_text(),
            "guest_header_has_login_link": guest_page.get_by_role("link", name="登录", exact=True).count() == 1,
        }
        shot(guest_page, "01-home-guest.png")
        shot(guest_page, "01-home-guest-full.png", full_page=True)

        # 9. Also capture the login page and the final admin changelist for the evidence bundle.
        guest_page.goto("/accounts/login/", wait_until="networkidle")
        shot(guest_page, "09-login.png")
        admin_page.goto("/admin/blogs/blogpost/", wait_until="networkidle")
        admin_rows = admin_page.locator("#result_list tbody tr").count()
        observations["steps"]["admin_changelist"] = {
            "status": 200,
            "rows": admin_rows,
            "revised_title_present": REVISED_TITLE in admin_page.locator("#result_list").inner_text(),
        }
        shot(admin_page, "02-admin-changelist.png")
        shot(admin_page, "02-admin-changelist-full.png", full_page=True)

        # 10. Anonymous write attempt is redirected to login rather than reaching a form.
        anonymous_new = guest_context.request.get(BASE_URL + "/posts/new/", max_redirects=0)
        anonymous_edit = guest_context.request.get(BASE_URL + f"/posts/{lin_post_id}/edit/", max_redirects=0)
        observations["steps"]["anonymous_write_attempts"] = {
            "new_post_status": anonymous_new.status,
            "new_post_location": anonymous_new.headers.get("location", ""),
            "edit_status": anonymous_edit.status,
            "edit_location": anonymous_edit.headers.get("location", ""),
        }
        if anonymous_new.status != 302 or anonymous_edit.status != 302:
            raise AssertionError("anonymous write routes were not protected")

        # 11. Read back final state from the database for the report's claims.
        from blogs.models import BlogPost

        post = BlogPost.objects.select_related("owner").get(pk=lin_post_id)
        observations["final_database_state"] = {
            "post_id": post.pk,
            "title": post.title,
            "owner_username": post.owner.username,
            "owner_is_still_lin": post.owner.username == "林晓",
            "body_contains_addition": "修订附记" in post.text,
            "total_posts": BlogPost.objects.count(),
        }
        if post.owner.username != "林晓" or post.title != REVISED_TITLE or "修订附记" not in post.text:
            raise AssertionError("database state did not match owner edit evidence")

        browser.close()

    out = EVIDENCE / "browser-results.json"
    out.write_text(json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    print(f"Captured {len(list(SHOTS.glob('*.png')))} screenshots in {SHOTS}")


if __name__ == "__main__":
    main()
