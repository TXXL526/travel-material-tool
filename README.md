# 旅行素材库 —— 手机端素材搜索下载工具

一个给「iPhone 剪映」用的旅游素材小工具：在手机 Safari 里搜目的地，图片/视频一键存相册，剪映直接从相册导入。

## 它做什么

- 输入目的地（中英文都行），自动从 **Pexels + Pixabay** 拉取可商用素材
- 图片 / 视频分开显示，一次最多 10 条（默认 10）
- 图片点「保存」，视频点「保存」→ Safari 分享 →「存储视频」→ 进相册
- 素材全部免费可商用，不担心搬运侵权

## 要准备什么（1 分钟）

需要免费的 API Key（二选一即可，两个都填素材更多）：

| 平台 | 申请地址 | 免费额度 |
|------|---------|---------|
| Pexels | https://www.pexels.com/api/ | 每月 200 次请求 |
| Pixabay | https://pixabay.com/api/docs/ | 每月 100 次请求 |

注册登录后，在对应页面「Create / New API Key」即可拿到一串字符。

## 怎么用（两种方式）

### 方式一：部署到免费网页，手机直接打开（推荐）

把 `index.html` 放到任意静态托管，手机 Safari 打开链接即可：

- **GitHub Pages**：新建仓库，上传 `index.html`，Settings → Pages → 启用，得到 `https://你的用户名.github.io/xxx/` 链接
- **Netlify / Vercel**：拖拽 `index.html` 文件夹进去，自动生成一个 https 链接，手机浏览器直接访问

第一次打开会弹出 ⚙️ 设置框，填入 API Key 点保存，Key 存在手机浏览器本地，之后就不用再填了。

### 方式二：同一个 Wi-Fi 下局域网访问（临时用）

在 Mac 上进入本目录，起个服务：

```bash
cd /Users/wanghongchen/claude/travel-material-tool
python3 -m http.server 8000
```

然后手机和电脑连同一个 Wi-Fi，手机 Safari 打开：

```
http://<你电脑的局域网IP>:8000
```

电脑 IP 查看：`ipconfig getifaddr en0`（或系统设置 → Wi-Fi → 详情里的 IP 地址）。

> 注意：这种方式关掉电脑服务手机就不能用了，适合临时快速试一下；长期用建议方式一。

## 进阶：电脑上批量下载（可选）

如果偶尔想一次性把某目的地几十条素材全下到电脑硬盘，用同目录下的 Python 脚本：

```bash
cd /Users/wanghongchen/claude/travel-material-tool
# 先编辑 config.json 填入 API Key
python3 fetch_material.py 巴厘岛 -n 10            # 图片+视频混合 10 条
python3 fetch_material.py 巴厘岛 -n 8 --type 图片  # 只要图片
python3 fetch_material.py 巴厘岛 -n 5 --type 视频  # 只要视频
python3 fetch_material.py 巴厘岛 --dry-run         # 只列链接不下载
```

## 版权提示

Pexels / Pixabay 素材免费可商用、无需署名，但注意：

- **不要**原样转卖或作为素材库二次分发（平台条款限制）
- 避免把素材用在明显贬损、误导性语境
- 建议在视频简介里简单标注「素材来源：Pexels / Pixabay」，账号更稳

## 文件说明

- `index.html` —— 手机端网页版（主要用这个）
- `fetch_material.py` —— 电脑端批量下载脚本（备用）
- `config.json` —— 电脑端脚本的 Key 配置
