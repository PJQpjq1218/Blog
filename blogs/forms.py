from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """Only the editorial fields are accepted from an author.

    ``owner`` and ``date_added`` are deliberately absent: ownership is set by
    the view from the authenticated session and dates are automatic.
    """

    class Meta:
        model = BlogPost
        fields = ("title", "text")
        labels = {"title": "文章标题", "text": "正文"}
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "text-input",
                    "placeholder": "给这篇文章起一个清晰、有吸引力的标题",
                    "autocomplete": "off",
                    "autofocus": True,
                }
            ),
            "text": forms.Textarea(
                attrs={
                    "class": "text-input textarea-input",
                    "placeholder": "从这里开始写下你的想法……",
                    "rows": 13,
                    "spellcheck": "false",
                }
            ),
        }
        error_messages = {
            "title": {"required": "请填写文章标题。"},
            "text": {"required": "请填写文章正文。"},
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 2:
            raise forms.ValidationError("标题至少需要 2 个字符。")
        return title

    def clean_text(self):
        text = self.cleaned_data["text"].replace("\r\n", "\n").strip()
        if len(text) < 10:
            raise forms.ValidationError("正文至少需要 10 个字符，请把想法写得更完整一些。")
        return text


class RegisterForm(UserCreationForm):
    """Django's audited password validation with concise Chinese labels."""

    username = forms.CharField(
        label="用户名",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "text-input",
                "placeholder": "例如：lin",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
        help_text="150 个字符以内，可使用字母、数字和 @ / . / + / - / _。",
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "密码"
        self.fields["password1"].widget.attrs.update(
            {"class": "text-input", "placeholder": "至少 8 位，避免过于简单", "autocomplete": "new-password"}
        )
        self.fields["password1"].help_text = "密码不能与用户名过于相似，也不能全部是数字。"
        self.fields["password2"].label = "确认密码"
        self.fields["password2"].widget.attrs.update(
            {"class": "text-input", "placeholder": "请再输入一次密码", "autocomplete": "new-password"}
        )
        self.fields["password2"].help_text = "为了减少输入错误，请重复输入上面的密码。"
