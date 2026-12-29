from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import BlogPostForm, RegisterForm
from .models import BlogPost


class PostListView(ListView):
    """Public home page: every post, oldest first."""

    model = BlogPost
    template_name = "blogs/post_list.html"
    context_object_name = "posts"

    def get_queryset(self):
        return BlogPost.objects.select_related("owner").order_by("date_added", "pk")


class PostDetailView(DetailView):
    """Public reading page."""

    model = BlogPost
    template_name = "blogs/post_detail.html"
    context_object_name = "post"

    def get_queryset(self):
        return BlogPost.objects.select_related("owner")


class PostCreateView(LoginRequiredMixin, CreateView):
    """Publish a new post as the signed-in user."""

    model = BlogPost
    form_class = BlogPostForm
    template_name = "blogs/post_form.html"

    def form_valid(self, form):
        # Ownership always comes from the session, never from request.POST.
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "文章已发布，现在所有访客都能读到它。")
        return response


class PostUpdateView(LoginRequiredMixin, UpdateView):
    """Edit an existing post, but only when the session user owns it."""

    model = BlogPost
    form_class = BlogPostForm
    template_name = "blogs/post_form.html"

    def get_queryset(self):
        # Apply the ownership boundary BEFORE binding or validating the form.
        # Another user's post behaves exactly like a missing post (HTTP 404).
        return BlogPost.objects.filter(owner=self.request.user)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "修改已保存。")
        return response


class RegisterView(CreateView):
    """Create a standard Django user, then sign them in."""

    form_class = RegisterForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("blogs:post_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, "注册成功，欢迎加入 Blog。现在可以写下第一篇文章了。")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["next"] = self.request.GET.get("next", "")
        return context
