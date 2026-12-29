from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    """Editorial interface used by the superuser to publish and curate posts."""

    list_display = ("title", "owner", "date_added")
    list_filter = ("owner", "date_added")
    search_fields = ("title", "text", "owner__username")
    ordering = ("date_added", "pk")
    readonly_fields = ("date_added",)
    fields = ("title", "text", "owner", "date_added")
    list_per_page = 20

    def get_form(self, request, obj=None, change=False, **kwargs):
        # New posts default to the signed-in administrator as their author.
        form = super().get_form(request, obj, change=change, **kwargs)
        if obj is None and "owner" in form.base_fields:
            form.base_fields["owner"].initial = request.user
        return form

    def save_model(self, request, obj, form, change):
        if obj.owner_id is None:
            obj.owner = request.user
        super().save_model(request, obj, form, change)
