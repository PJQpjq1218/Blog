# Blog · 砚边

一个用 Django 实现的公开写作博客：**所有人可以阅读，注册用户可以写作，作者只能修改自己的文章**。  
本项目对应课程小项目 **19-1 Blog + 19-5 Protected Blog**，同时完成了模板设计、后台内容管理、自动化测试与真实浏览器证据采集。

实验报告：[PDF 版（5 页）](docs/report/Blog_Experiment_Report.pdf) · [LaTeX 源文件](docs/report/main.tex)

![Blog 首页：匿名访客看到的公开时间线](docs/screenshots/01-home-guest.png)

## 1. 任务完成情况

| 作业要求 | 实现与可核验证据 |
|---|---|
| 19-1 新建名为 `Blog` 的 Django 项目 | 项目根目录为 `Blog/`，`manage.py`、`Blog/settings.py`、`Blog/urls.py` 均由 Django 5.2.20 生成后定制 |
| 在项目中创建 `blogs` app | `blogs/apps.py` 中 `BlogsConfig.name = "blogs"`，已加入 `INSTALLED_APPS` |
| 模型 `BlogPost` 含 `title`、`text`、`date_added` | `blogs/models.py`；另有必需的外键 `owner`，迁移见 `blogs/migrations/0001_initial.py` |
| 创建超级用户并用 admin 发布几篇短文 | 管理后台 `Blog 内容管理` 已注册 `BlogPost`；真实运行中超级用户 `佳琦` 通过 `/admin/blogs/blogpost/add/` 发布 3 篇，名单截图与浏览器记录见下文 |
| 首页按时间顺序显示全部文章 | `PostListView` 查询 `order_by("date_added", "pk")`，按**从早到晚**显示全部 5 篇；同时间戳以主键稳定排序 |
| 新建文章表单、编辑文章表单 | `/posts/new/` 使用 `BlogPostForm`，`/posts/<pk>/edit/` 复用同一表单；表单只接收 `title`、`text` |
| 实际填写表单并确认有效 | 浏览器中注册 `林晓`、`陈墨` 并各发布 1 篇；`林晓`打开回填表单，修改标题并追加正文，保存后详情页和首页立即更新 |
| 19-5 每篇文章关联特定用户 | `owner = ForeignKey(settings.AUTH_USER_MODEL, on_delete=CASCADE)`，不可为空；后台新文章默认作者为当前管理员 |
| 所有文章可公开访问 | 匿名访问 `/` 与 `/posts/<pk>/` 均为 HTTP 200；截图 `01-home-guest.png` 与浏览器记录 `public_home.anonymous_status = 200` |
| 只有注册用户可以发布、编辑 | `PostCreateView`、`PostUpdateView` 均继承 `LoginRequiredMixin`；匿名 GET/POST 写入路由返回 302，跳转登录页并保留 `next` |
| 编辑前确认文章属于当前用户 | `PostUpdateView.get_queryset()` **先**过滤 `owner=request.user`；表单绑定、校验和保存都只会拿到自己的文章。其他用户对他人文章做 GET 或携带合法 CSRF 的 POST 都是 HTTP 404，数据不变 |

## 2. 界面与功能

- **公开首页**：头条式排版、公开文章总数、按时间线的文章卡片。卡片显示序号、作者、发布日期、摘要、字数。
- **公开详情页**：完整正文、作者署名与时间；仅作者本人登录后可见“编辑本文”和“修改我的文章”。
- **注册 / 登录 / 退出**：注册复用 Django `UserCreationForm` 的用户名、密码强度与两次密码一致性校验；注册成功自动登录；退出只接受 POST。
- **写作台**：登录用户通过带样式的表单发布文章；服务端自动写入当前用户为作者，自动生成 `date_added`。
- **编辑页**：打开时回填原值；保存后保留原作者与原始发布时间，不产生重复文章。
- **Django Admin**：自定义中文站点标题，文章列表可按作者/日期筛选、搜索，展示 `title / owner / date_added`。
- **反馈与可访问性**：成功提示、字段级中文校验提示、跳转正文链接、键盘焦点样式、语义化标签、响应式布局。
- **零外部前端依赖**：所有 CSS 和 SVG 图标均在仓库内，断网也能完整显示。

### 真实页面截图

| 公开首页（匿名，5 篇，按时间升序） | 后台文章列表（超级用户） |
|---|---|
| ![](docs/screenshots/01-home-guest.png) | ![](docs/screenshots/02-admin-changelist.png) |

| 登录用户填写新文章表单 | 作者保存修改后的详情页（提示“修改已保存。”） |
|---|---|
| ![](docs/screenshots/04-writing-desk.png) | ![](docs/screenshots/08-edit-success.png) |

更多截图：`docs/screenshots/03-registration-success.png`、`05-owner-post-detail.png`、`06-edit-prefilled.png`、`07-edit-modified.png`、`09-login.png`，以及两张 `*-full.png` 全页图。

## 3. 快速开始

环境：Python 3.12、Django 5.2.20、SQLite 3（Python 自带）。测试环境为 Windows；代码本身不依赖平台。

```powershell
# 在 Blog/ 目录（含 manage.py）执行
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

macOS / Linux 把激活命令换成 `source .venv/bin/activate` 即可。启动后访问 <http://127.0.0.1:8000/>，后台为 <http://127.0.0.1:8000/admin/>。

首次启动数据库为空。在首页注册普通用户后即可写作；也可先运行可选演示数据命令（**仅本地演示**）：

```powershell
$env:BLOG_DEMO_PASSWORD = "BlogDemo!2026"
python manage.py seed_demo
```

`seed_demo` 是幂等的，会创建 3 个演示账号（超级用户 `佳琦`、普通用户 `林晓` 和 `陈墨`）与 5 篇原始短文；默认密码仅为 `BlogDemo!2026`，可用环境变量覆盖。**不要在生产环境使用固定演示密码。** 本报告截图所用的 5 篇文章、3 个用户以及文末“修订附记”是在全新数据库上通过真实浏览器交互产生的，不是用 `seed_demo` 直接灌入的；`db.sqlite3` 被 `.gitignore` 排除，不进入仓库。

## 4. 路由与权限矩阵

| 方法与路径 | 视图 | 匿名访客 | 已登录普通用户 | 非文章作者 |
|---|---|---|---|---|
| `GET /` | `PostListView` | 200，阅读全部 | 200 | 200 |
| `GET /posts/<pk>/` | `PostDetailView` | 200 | 200 | 200 |
| `GET/POST /posts/new/` | `PostCreateView` | 302 → 登录 | 200 / 发布 | 不适用 |
| `GET/POST /posts/<pk>/edit/` | `PostUpdateView` | 302 → 登录 | 仅自己的文章 200 / 保存 | **404（GET 与 POST 都是）** |
| `/accounts/register/` | `RegisterView` | 200 / 创建账号 | 可访问 | — |
| `/accounts/login/`、`/accounts/logout/` | Django Auth Views | 登录可用；退出 POST | 登录/退出 | — |
| `/admin/blogs/blogpost/` | `BlogPostAdmin` | 302 → 管理员登录 | 302，非 staff 无权限 | 仅 staff 可进 |

权限不是只靠模板“隐藏按钮”。即使用户手动输入他人的 `/edit/` 地址，或者构造包含合法 CSRF token 的 POST，也会在 `get_object()` 阶段得到 404，不会进入 `form_valid()`。

## 5. 核心设计

### 5.1 数据模型

```python
class BlogPost(models.Model):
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
```

- `auto_now_add=True`：创建时由 Django 写入时间，不允许客户端伪造发布时间。
- `owner` 非空：每篇文章都必须属于某个用户；删除用户时其文章级联删除。
- 排序：首页 `PostListView.get_queryset()` 使用 `select_related("owner").order_by("date_added", "pk")`，减少 N+1 查询，并以主键保证同一时刻发布时的确定顺序。

### 5.2 表单与服务端归属

`BlogPostForm.Meta.fields = ("title", "text")`，不包含 `owner` 和 `date_added`。`PostCreateView.form_valid()` 在保存前执行 `form.instance.owner = self.request.user`，所以请求体里额外的 `owner=<别人 id>` 不会生效。编辑视图更早一步：

```python
class PostUpdateView(LoginRequiredMixin, UpdateView):
    model = BlogPost
    form_class = BlogPostForm

    def get_queryset(self):
        # 在绑定或校验表单之前，把可编辑范围限制为当前登录用户自己的文章
        return BlogPost.objects.filter(owner=self.request.user)
```

`UpdateView.post()` 先调用 `self.get_object()` 再实例化表单，因此他人的文章在表单处理之前就已是 404，POST 数据是什么、是否合法都不影响结果。模板只对 `user == post.owner` 显示编辑入口，作为体验层的第二道防线。

### 5.3 认证与安全

- 使用 Django 内置 session 登录、`LoginRequiredMixin`、`UserCreationForm` 和 `contrib.auth` 密码哈希，不自行存储明文或自制加密。
- 密码校验器保持默认四项：与用户名相似、最小长度、常见密码、纯数字。
- 所有修改状态的表单含 `{% csrf_token %}`；退出使用 POST，防止日志伪造。
- 表单在客户端和服务端同时约束：标题 2–180 字符、正文至少 10 字符；错误有中文字段提示。
- `DEBUG`、`SECRET_KEY`、`ALLOWED_HOSTS` 可由环境变量 `DJANGO_DEBUG`、`DJANGO_SECRET_KEY`、`DJANGO_ALLOWED_HOSTS` 配置。仓库内默认密钥只供本地开发。

## 6. 自动化测试

```powershell
python manage.py test blogs -v 2
```

**实际结果：`Ran 30 tests … OK`，0 失败。** 完整原始输出保存在 [`docs/evidence/tests.txt`](docs/evidence/tests.txt)，测试代码为 [`blogs/tests.py`](blogs/tests.py)。

| 测试类 | 数量 | 验证点 |
|---|---:|---|
| `BlogPostModelTests` | 4 | `__str__`、详情 URL、作者外键与级联删除、表单不暴露归属字段 |
| `PublicReadingTests` | 5 | 首页/详情公开、全部文章按时间升序、同时间用主键、404、作者显示、匿名详情无编辑入口 |
| `RegistrationAndSessionTests` | 4 | 注册页公开、密码哈希与自动登录、密码不一致拒绝、登录 `next`、退出仅 POST |
| `ProtectedWritingTests` | 13 | 匿名 GET/POST 新建与编辑被重定向；合法用户新建/编辑；伪造 `owner` 无效；非法表单不入库；他人 GET、合法 POST、非法 POST 都 404 且原文不变；作者与时间保持不变 |
| `AdminWorkflowTests` | 3 | 超管可访问文章后台、后台新建默认作者正确并写库、普通用户无法进入 admin |
| `SeedDemoCommandTests` | 1 | 演示命令生成 3 用户/5 文章，重复执行不增加数据 |

## 7. 真实浏览器证据

测试数据库之外，本项目还在真实的本地 HTTP 服务与 Microsoft Edge（Playwright 无头驱动）上走完端到端流程，输出保存在 [`docs/evidence/browser-results.json`](docs/evidence/browser-results.json)：

- 超级用户从 `/admin/login/` 登录，在 admin 增页发布 3 篇、保存成功；新增表单默认作者为当前管理员。
- 新用户 `林晓`、`陈墨` 通过公开注册页创建，并在写作台提交文章成功（分别得到 `/posts/2/`、`/posts/3/`）。
- 最终匿名首页 HTTP 200，显示 5 篇文章，顺序为：`慢下来，才看得见` → `在图书馆靠窗的位置（修订版）` → `雨后的校园，值得慢慢走一遍` → `把问题写下来，答案就有了形状` → `给刚开始写作的人的三句话`。
- `林晓`打开编辑页时标题和正文均正确回填；改标题、追加“修订附记”后保存，详情页标题更新、提示“修改已保存。”；数据库回读 `owner` 仍是 `林晓`。
- `陈墨`对 `林晓`的文章请求编辑：`GET /posts/2/edit/` 与携带合法会话、CSRF token、表单数据的 `POST` 都得到 **404**，文章没有改变。
- 匿名请求新建与编辑写入路由均得到 **302**，`Location` 为 `/accounts/login/?next=...`。
- 管理员最终列表显示 5 行，包含修订后的标题。

复现该证据需在一个全新的本地数据库上先执行迁移并创建超级用户 `佳琦`，启动 `127.0.0.1:8765`，安装 `requirements-dev.txt` 后设置 `BLOG_EVIDENCE_ADMIN_PASSWORD`、`BLOG_EVIDENCE_LIN_PASSWORD`、`BLOG_EVIDENCE_CHEN_PASSWORD`，再执行 `python docs/evidence/capture.py`。脚本不含任何密码，截图由 Edge 实际渲染，不是合成图或设计稿。

## 8. 代码结构

```text
Blog/
├── manage.py
├── requirements.txt              # 运行依赖：Django==5.2.20
├── requirements-dev.txt          # 仅采集截图的 Playwright
├── README.md
├── Blog/                         # 项目配置
│   ├── settings.py               # app、模板、静态文件、时区、登录跳转
│   ├── urls.py                   # /admin、/accounts、include(blogs.urls)
│   ├── asgi.py / wsgi.py
├── blogs/                        # 唯一业务 app
│   ├── models.py                 # BlogPost
│   ├── admin.py                  # 后台注册、默认作者、列表与筛选
│   ├── forms.py                  # BlogPostForm、RegisterForm
│   ├── views.py                  # 5 个页面视图（列表、详情、新建、编辑、注册）
│   ├── urls.py                   # 命名空间 blogs
│   ├── tests.py                  # 30 个自动化测试
│   ├── demo_content.py           # 演示文案数据
│   ├── migrations/0001_initial.py
│   ├── management/commands/seed_demo.py
│   ├── templates/blogs/          # base、首页、详情、写作台
│   ├── templates/registration/   # 登录、注册
│   └── static/blogs/             # 自包含 site.css、favicon.svg
└── docs/
    ├── screenshots/              # 11 张真实页面 PNG（含 2 张全页图）
    ├── evidence/                 # 测试、浏览器状态、部署检查、capture.py
    └── report/                   # LaTeX 源文件与编译后的实验报告 PDF
```

页面请求到数据库的主线：`urls.py → PostListView/PostCreateView/... → BlogPostForm → BlogPost → ORM(SQLite) → templates`。后台走 `admin.site.urls → BlogPostAdmin → BlogPost`。

## 9. 提交记录与可复现性

仓库按真实开发顺序保留提交（`git log --oneline --decorate` 可查），本次实际执行过脚手架、后端与界面、测试、文档与报告等阶段；提交时间为真实生成时间，作者配置与 GitHub 账号 `PJQpjq1218` 关联。没有把大体积虚拟环境、数据库、缓存或密码写进版本库。

依赖清单在 `requirements.txt`；数据库结构由迁移获得；界面所需静态资源全部入库；演示内容可由 `seed_demo` 获取，原始截图与测试输出作为独立证据保留。任何人都可以在空目录中仅凭仓库重建项目并运行测试。

## 10. 已知边界

这是一个课程范围内的本地开发项目，不是面向公网的生产部署。`python manage.py check --deploy` 在本地开发默认配置下会提示 6 项安全加固项（HTTPS 重定向、HSTS、安全 Cookie、独立生产密钥、关闭 DEBUG），原始输出见 [`docs/evidence/deploy-check.txt`](docs/evidence/deploy-check.txt)。部署到公网前应使用生产 WSGI/ASGI 服务器、HTTPS 反向代理、新的强随机密钥与安全 Cookie/HTTPS 配置，并重新运行部署检查。当前功能本身不依赖这些部署设置，故本地复现保持 `DEBUG=True` 与 SQLite。

其他边界：未实现富文本/Markdown 渲染，正文按纯文本安全转义并保留换行；未实现分页，首页一次展示全部文章符合本题要求；未实现找回密码、评论、图片上传等扩展功能。
