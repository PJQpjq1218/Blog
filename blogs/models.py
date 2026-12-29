from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    """A public essay written by exactly one registered user."""

    title = models.CharField("标题", max_length=180)
    text = models.TextField("正文")
    date_added = models.DateTimeField("发布日期", auto_now_add=True, db_index=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blog_posts",
        verbose_name="作者",
    )

    class Meta:
        ordering = ("date_added", "pk")
        verbose_name = "博客文章"
        verbose_name_plural = "博客文章"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blogs:post_detail", args=[self.pk])
