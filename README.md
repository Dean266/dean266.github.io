# 袁民成的笔记 · 站点工程说明

## 结构

```
site/
  site.json          站点名、定位句、导航、进度条等配置
  build.py           生成器（Python 3，无第三方依赖）
  content/posts/*.md 文章（Markdown + 头部字段）
  content/pages/*.md 单页（关于）
  static/style.css   样式
  static/media/      上传的封面图、照片（可选）
  public/            生成结果，部署用
  .pages.yml         Pages CMS 后台的字段定义
  .github/workflows/deploy.yml  GitHub Actions 自动构建发布
```

## 本地预览

```bash
python3 build.py          # 生成 public/
open public/index.html    # 浏览器打开
```

## 发布

1. GitHub 建仓库 `dean266.github.io`（公开）。
2. Settings → Pages → Source 选 GitHub Actions。
3. 推送代码到 main，Actions 自动构建并部署，地址 https://dean266.github.io。
4. 绑定自有域名时：仓库 Settings → Pages → Custom domain 填域名，再到域名商加 CNAME 指向 `dean266.github.io`。

## 每周更新流程

1. 浏览器打开 Pages CMS（app.pagescms.org），GitHub 登录并授权本仓库。
2. 新建文章，填标题、短名（英文，发布后不改）、类型、日期、摘要，写正文。
3. `草稿` 打开时不上首页、不进档案；确认后关闭草稿再保存。
4. 保存即触发 GitHub Actions，约 1 分钟后线上可见。

## 字段

| 字段 | 作用 |
|---|---|
| title / slug | 标题与网址短名 |
| type | 方法论 / 工具 / 田野 / 复盘 / 随笔，决定封面配色与筛选 |
| date / updated | 首发日期、最近更新，同时点亮周格子 |
| version / status | 版本号、新发或迭代，显示在卡片底部 |
| draft | 草稿状态；首页统计与连续周数只算已发布 |
| summary | 卡片上的一句话摘要 |
| cover | 填 `auto` 自动生成标题封面；填 `media/xxx.jpg` 用上传封面 |
| cover_alt | 封面替代文字，必填 |
| changelog | 迭代记录，格式 `2027-02-01 补了三个反例`，迭代日期也会计入周格子 |

## 自定义封面

把图片放进 `static/media/`，例如 `static/media/why-public.jpg`，文章头部写：

```
cover: media/why-public.jpg
```

没写或填 `auto`，则使用程序生成的标题封面（`covers/<slug>.svg`）。
