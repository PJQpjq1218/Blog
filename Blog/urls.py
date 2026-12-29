from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from blogs import views as blog_views

admin.site.site_header = "Blog 内容管理"
admin.site.site_title = "Blog Admin"
admin.site.index_title = "文章与作者管理"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("blogs.urls")),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/register/", blog_views.RegisterView.as_view(), name="register"),
]
