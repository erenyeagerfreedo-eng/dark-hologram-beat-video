# 前置环境、软件依赖与硬件基准

在启动任何场景构建前，先运行 `python scripts/check_env.py` 自动检测本机是否满足下列依赖。

## 1. 必需软件清单

| 软件 | 推荐版本 | 用途 | 关键注意事项 |
| :--- | :--- | :--- | :--- |
| **Blender** | **4.2 LTS**（最低 4.0） | Cycles 路径追踪、3D 字体、物理碎地、合成器 `STREAKS` | Blender 4.2 的 `CompositorNodeLensdist` 用位置索引 `inputs[1]=Distort`, `inputs[2]=Dispersion` |
| **FFmpeg + ffprobe** | **6.x – 9.x**（完整版，含 `libx264` + `aac` + `drawtext`） | 提取音轨、音画偏移检测、超采样狠震、电影 S 曲线、35mm 颗粒、混音、对照拼接 | **FFmpeg ≥ 9** 用 `-/filter_complex <file>`；**FFmpeg 6–8** 用 `-filter_complex_script <file>`（注意部分精简版如剪映自带 ffmpeg 不含 `libx264`/`-crf`，后期编码务必用完整版！） |
| **Microsoft Edge 或 Google Chrome** | 任意近两年版本 | Headless 导出 `1920×1080` 透明 RGBA 矢量 2D 副标 PNG | 必须传独立临时 `--user-data-dir`，否则会与已打开浏览器抢 pipe 锁 |
| **Python** | **3.8+** | 运行 `check_env.py`、`extract_beat_clock.py`、`render_2d_subtitles.py` | 三个自带脚本均**零第三方 pip 依赖**（装有 `numpy` 时节拍脚本可额外提速） |

## 2. 各平台安装命令

### Windows（PowerShell）
```powershell
# FFmpeg (Essentials full libx264 build)
winget install Gyan.FFmpeg.Essentials

# Blender 4.2 LTS (recommended portable zip to avoid polluting system paths)
# Download from https://download.blender.org/release/Blender4.2/
# e.g. blender-4.2.9-windows-x64.zip -> extract to D:\tools\blender\

# Edge is preinstalled on Windows 10/11; Chrome also works:
winget install Google.Chrome
```

### macOS（Homebrew）
```bash
brew install --cask blender
brew install ffmpeg
brew install --cask google-chrome
```

### Linux（Ubuntu / Debian）
```bash
sudo apt update && sudo apt install -y ffmpeg chromium-browser fonts-noto-cjk
# Download Blender 4.2 LTS Linux tarball from https://download.blender.org/release/Blender4.2/
```

## 3. 推荐字体清单

| 用途 | 推荐字体 | Windows 常见路径 |
| :--- | :--- | :--- |
| 无衬线粗体（副标 / 现代标题） | **Noto Sans SC Bold** / **思源黑体** / 微软雅黑 | `C:\Windows\Fonts\Noto Sans SC Bold (TrueType).otf` |
| 重衬线标题（主视觉大片感） | **Source Han Serif SC Heavy** / **思源宋体 Heavy** | `C:\Windows\Fonts\Source Han Serif SC Heavy (TrueType).ttf` |
| 狂草/书法视觉锚点 | **STXINGKA**（华文行楷） | `C:\Windows\Fonts\STXINGKA.TTF` |
| 数学公式 / 巨型英文数字 (`A+`, `99.9`) | **Cambria Bold** | `C:\Windows\Fonts\cambriab.ttf` |

> 若缺少 `Noto Sans SC` 或 `Source Han Serif SC`，可从 Google Fonts / Adobe 开源仓库下载 `.otf`/`.ttf` 安装，或在 `scene_act_template.py` 顶部替换为你本机已安装字体路径。

## 4. GPU 后端与实测渲染速度基准

`templates/cinema_lookdev_lib.py` 的 `setup_cycles_scene(..., engine='AUTO')` 会按 **`OPTIX → CUDA → HIP → METAL → CPU`** 自动探测可用加速后端，并强制设置 `sc.render.use_persistent_data = False` 以防长批次驱动崩溃。

| 硬件档位 | 3 张 `1920×1080 / 20spp` 定标静帧 | `1280×720 / 12–14spp` 单帧 | 35s 全片（`836` 帧）总渲染 |
| :--- | :--- | :--- | :--- |
| **AMD Radeon 780M 核显 (Cycles HIP，实测基准)** | `~40–70s` | `~6.0–8.2s/帧` | `~1.5–1.8 小时`（分批稳跑，零崩溃） |
| **RTX 3060 / 4060 (OptiX)** | `~10–18s` | `~1.0–2.0s/帧` | `~15–25 分钟` |
| **RTX 4080 / 4090 (OptiX)** | `~4–8s` | `~0.4–0.9s/帧` | `~6–12 分钟` |
| **Apple M2 / M3 Pro (Metal)** | `~15–25s` | `~1.5–3.0s/帧` | `~22–40 分钟` |
| **纯 CPU (8–16 核)** | `~2–4 分钟` | `~18–35s/帧` | 建议降采样至 `8spp` 或租用 GPU |

## 5. 为什么不要用“写实 AI 生图/视频”混拼？

我们在前期实测验证过用 AI 生成写实 VFX 视频/底片与 Blender/2D 标题混拼：写实海浪、地球贴图与原片暗黑全息能量粒子美学严重割裂，且 2D CSS 大标题远不如 Blender 真 3D 倒角金属字。因此锁定 **Road-1**：100% 统一 Blender 真 3D + 仅小号白色副标使用 2D 透明矢量 PNG + FFmpeg 秒级后期狠震/胶片收光。
