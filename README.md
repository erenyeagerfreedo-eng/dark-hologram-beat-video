# dark-hologram-beat-video

> **暗黑全息能量粒子高燃卡点 3D 宣传片通用 AI Skill**  
> 一套经过完整 `34.84s` 1080p 终版宣传片验证、**零外部项目依赖**的跨 AI 技能包。封装了 **Blender 4.2+ Cycles 电影级着色器**、**四级多尺度碎地物理**、**5ms 瞬态恒定节拍母钟**、**Edge/Chrome Headless 透明矢量副标**与 **FFmpeg 6–9 电影后期总装管线**。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Blender 4.2+ Cycles](https://img.shields.io/badge/Blender-4.2%2B%20Cycles-orange.svg)](https://www.blender.org/)
[![FFmpeg 6-9](https://img.shields.io/badge/FFmpeg-6--9-green.svg)](https://ffmpeg.org/)
[![Headless Edge/Chrome](https://img.shields.io/badge/Subtitles-Edge%20%2F%20Chrome%20Headless-0078D4.svg)](https://www.microsoft.com/edge)
[![Cross-AI Skill](https://img.shields.io/badge/AI%20Skill-Antigravity%20%7C%20Claude%20Code%20%7C%20Cursor%20%7C%20Codex-8A2BE2.svg)](#跨-ai-工具快速接入)

---

## 🎬 成品宣传片预览

示例成品：**山东大学软件园校区 × 王牌数学 `34.84s` v4.0 终版**（`1920×1080`、`24fps`、836 帧全 Cycles 渲染、毫秒级鼓点锁定）。

[![成品高光预览](./assets/demo_preview.gif)](https://github.com/erenyeagerfreedo-eng/dark-hologram-beat-video/releases/tag/v1.0.0)

> 上方动图为全片 5 段高光集锦（开篇锁定爆破 → 专业矩阵 → 王牌数学蓄力与四级碎地 DROP → 莫比乌斯环与能量地球巅峰 → 红金落版），点击即可前往 Release 页面观看/下载完整有声版本。

| 版本 | 规格 | 下载 / 观看链接 |
| :--- | :--- | :--- |
| **1080p 完整有声母版** | `1920×1080` / `24fps` / H.264 `yuv420p` + AAC `48kHz` 立体声 / `65.7 MB` | [下载 1080p 母版](https://github.com/erenyeagerfreedo-eng/dark-hologram-beat-video/releases/download/v1.0.0/SDU_SoftwarePark_Math_v4_1080p_Master.mp4) |
| **720p 轻量有声预览版** | `1280×720` / `24fps` / H.264 + AAC / `8.65 MB`（适合快速预览与网页上传分享） | [下载 720p 预览版](https://github.com/erenyeagerfreedo-eng/dark-hologram-beat-video/releases/download/v1.0.0/SDU_SoftwarePark_Math_v4_720p_Web.mp4) |
| **Release 总页** | `v1.0.0` 全部发布文件与更新说明 | [前往 Releases v1.0.0](https://github.com/erenyeagerfreedo-eng/dark-hologram-beat-video/releases/tag/v1.0.0) |

### ✨ v3.2 → v4.0 电影质感蜕变对比（消除“泡沫荧光字”与灰地板）

![v3.2 vs v4.0 Look-Dev 对比](./assets/compare_v32_vs_v4.png)

### 🎞️ 全片 18 帧高清分镜总览

**前半程（开篇 2×5 抽签跳灯 → 锁定裂纹爆破 → 学科/专业矩阵展示）：**

![全片分镜 p1](./assets/qa_full_v4_p1.png)

**后半程（多视角特写蓄力 → 王牌数学四级碎地 DROP → 莫比乌斯环与三层能量地球 → 红金落版）：**

![全片分镜 p2](./assets/qa_full_v4_p2.png)

---

## 🌟 为什么做这个 Skill（不止适用于高校主题）

这套技能包的核心能力与**具体题材 100% 解耦**。示例视频虽然是高校王牌专业宣传片，但所有底层模块都是通用资产：

- **高校 / 院系 / 招生宣讲**：校徽 2×5 抽签开篇、专业元素矩阵、王牌学科高潮爆破、校训落版。
- **科技 / 硬件新品发布**：产品 Logo 破冰亮相、核心参数巨型数字、芯片/光路/力学结构特写与高潮揭幕。
- **社团 / 赛事 / 活动预告**：分幕色调弧线、鼓点狠震节奏、多视角快切蓄力、Slogan 清晰收尾。
- **游戏 / 电竞 / 年度总结**：暗黑全息能量美学、四级碎地物理爆发、丝滑转场与电影级胶片收光。

核心亮点包括：
- **暗黑拉丝黑曜钛金 3D 大字**：采用 `Principled BSDF (Metallic=0.96)` + `ShaderNodeBevel` 锋利炽金棱边 + 隐形冷暖棚拍反射灯带，彻底告别廉价的整面奶油荧光字。
- **四级多尺度碎地物理**：掀裂巨型玄武岩大板 + 重型尖锐飞石 + 细长尖角碎渣 + 针尖火星（`stretch_z=1.7`），配合径向熔裂冲击波，打造真实“把地面震碎”的爽感。
- **5ms 瞬态恒定节拍母钟**：抛弃滞后 `100–212ms` 的粗窗口低频能量检测，通过宽带瞬态通量拟合恒定 `BPM / P / phi` 并预置 `PRE_LEAD=0.020s`，实现毫秒级音画死锁。
- **16 条实战避坑指南**：从 AMD HIP 稳定性、FFmpeg 9 参数变更到 Edge Pipe 锁、文字与粒子避让，全部沉淀为可执行规则。

---

## 🏗️ Road-1 三段式技术架构

前期实测证明：把写实 AI 生图/视频硬拼进暗黑全息 3D 会造成严重画风割裂，而在 3D 场景里直接渲染小号白字又会被景深和降噪糊掉。因此本 Skill 严格采用经过验证的 **Road-1 职责分工**：

```text
Blender 4.2+ Cycles          Edge / Chrome Headless         FFmpeg 6–9
├─ 全 3D 场景与英雄主体  ──►  ├─ 仅导出 1920×1080 透明  ──►  ├─ 2160×1215 超采样狠震
├─ 拉丝黑曜钛金 3D 大字        │   RGBA 矢量 2D 小副标        ├─ 鼓点闪白与 S 曲线调色
├─ 四级碎地与光学能量丝        └─ 边缘绝对锐利无糊字          ├─ 35mm 动态胶片微颗粒
└─ 隐形棚拍反射 + STREAKS                                    └─ 原音 + 高通音效混音总装
```

---

## 📦 前置环境与硬件耗时基准

完整跨平台安装命令、字体清单和排障说明见 [`references/prerequisites-and-setup.md`](./references/prerequisites-and-setup.md)。

| 依赖 | 推荐版本 | 说明 |
| :--- | :--- | :--- |
| **Blender** | **4.2 LTS**（最低 4.0） | Cycles 路径追踪、3D 字体倒角、四级碎地、合成器 `STREAKS` |
| **FFmpeg + ffprobe** | **6.x – 9.x** 完整版（含 `libx264` + `aac`） | 自动适配 FFmpeg ≥ 9 的 `-/filter_complex` 与 6–8 的 `-filter_complex_script` |
| **Edge 或 Chrome** | 近两年版本 | Headless 导出 `1920×1080` 透明矢量 2D 副标 PNG |
| **Python** | **3.8+** | 三个辅助脚本均**零第三方 pip 依赖** |

### 实测渲染耗时参考（`836` 帧 / `34.84s`）

模板脚本 `templates/cinema_lookdev_lib.py` 会按 `OPTIX → CUDA → HIP → METAL → CPU` 自动选择可用后端，并强制 `use_persistent_data = False` 保证长批次稳定：

| 硬件档位 | 3 张 `1080p / 20spp` 定标静帧 | `720p / 12–14spp` 单帧 | 全片 `836` 帧总耗时 |
| :--- | :--- | :--- | :--- |
| **AMD Radeon 780M 核显（实测基准）** | `~40–70s` | `~6.0–8.2s/帧` | `~1.5–1.8 小时` |
| **RTX 3060 / 4060 (OptiX)** | `~10–18s` | `~1.0–2.0s/帧` | `~15–25 分钟` |
| **RTX 4080 / 4090 (OptiX)** | `~4–8s` | `~0.4–0.9s/帧` | `~6–12 分钟` |
| **Apple M2 / M3 Pro (Metal)** | `~15–25s` | `~1.5–3.0s/帧` | `~22–40 分钟` |

---

## 🚀 跨 AI 工具快速接入

直接克隆本仓库（或下载 zip 解压）到对应 AI 工具的 Skills 目录即可：

```bash
git clone https://github.com/erenyeagerfreedo-eng/dark-hologram-beat-video.git
```

| AI 工具 | 放置位置 / 使用方式 |
| :--- | :--- |
| **Antigravity** | 放入项目 `.agents/skills/dark-hologram-beat-video/` 或全局 `~/.gemini/config/skills/dark-hologram-beat-video/` |
| **Claude Code** | 放入项目 `.claude/skills/dark-hologram-beat-video/` 或全局 `~/.claude/skills/dark-hologram-beat-video/` |
| **Cursor** | 放入项目 `.agents/skills/dark-hologram-beat-video/`，或在对话中 `@SKILL.md` 引用 |
| **Codex / Gemini CLI** | 放入项目 `.agents/skills/dark-hologram-beat-video/`，首句提示读取 `SKILL.md` |
| **网页版 ChatGPT / Claude / Gemini** | 上传本仓库打包的 zip，或粘贴 `SKILL.md` + `references/shaders-and-physics-recipes.md` |

### 开箱即用首句 Prompt 模板

```text
请先阅读 .agents/skills/dark-hologram-beat-video/SKILL.md，按其中的 7 步流程和强制质量闸门，
为【XX大学 / XX产品 / XX社团】制作一支暗黑全息能量粒子高燃卡点宣传片：
- 参考视频/背景音乐：<路径>
- 时长与分幕：<开篇抽签 → 展示核心卖点/专业 → 高潮爆发 → 落版>
- 色调弧线：<如：蓝金开篇 → 翡翠展示 → 黑金高潮 → 红金落版>
- 约束：先跑环境体检与恒定节拍提取，再先出 3 张原生 1920×1080 / 20spp Look-Dev 定标静帧给我验收，绝不要盲渲全片！
```

---

## 📂 仓库结构与 7 步质量闸门

```text
dark-hologram-beat-video/
├── SKILL.md                                  # 主工作流规范（标准 YAML frontmatter，AI 直接读取执行）
├── README.md                                 # 开源中文说明与成品预览（本文件）
├── LICENSE                                   # MIT License
├── .gitignore
├── assets/
│   ├── demo_preview.gif                      # 主页自动播放高光集锦动图
│   ├── compare_v32_vs_v4.png                 # v3.2 → v4.0 质感蜕变对比图
│   ├── qa_full_v4_p1.png                     # 全片前半程 9 宫格分镜
│   └── qa_full_v4_p2.png                     # 全片后半程 9 宫格分镜
├── references/
│   ├── prerequisites-and-setup.md            # 前置软件依赖、跨平台安装、字体与硬件耗时基准
│   ├── shaders-and-physics-recipes.md        # 5 大电影级 Cycles 着色器 + 四级碎地物理 + 构图铁律
│   └── pitfalls-and-troubleshooting.md       # 16 条实战血泪避坑指南（症状 → 根因 → 解法）
├── scripts/
│   ├── check_env.py                          # 一键环境体检（Blender / FFmpeg 分支 / Edge / 字体）
│   ├── extract_beat_clock.py                 # 5ms 瞬态通量恒定节拍母钟拟合 + 音画偏移检测
│   └── render_2d_subtitles.py                # 批量导出 1920×1080 透明矢量 2D 副标 PNG 并校验
└── templates/
    ├── cinema_lookdev_lib.py                 # 自包含电影质感与四级碎地 Python 库（零外部依赖）
    ├── scene_act_template.py                 # 通用单幕 Blender 模板（支持 --lookdev/--test/--hq/--ranges）
    ├── render_runner_template.ps1            # PowerShell 单 GPU 串行渲染与增量补渲启动器
    └── post_assemble_template.ps1            # FFmpeg 原生 1080p 电影后期总装模板（自动兼容 FFmpeg 6–9）
```

### 7 步核心流程与强制闸门

1. **环境体检**：运行 `python scripts/check_env.py`，确认 Blender、FFmpeg、Edge/Chrome 与字体就绪。
2. **恒定节拍母钟**：运行 `python scripts/extract_beat_clock.py`，锁定 `BEAT_P`、`BEAT_PHI` 与 `PRE_LEAD=0.020s`。
3. **蓝图定案**：先确定三段色调弧线、居中大字净空规则、开篇跳灯与高潮三连特写节奏。
4. **3 帧 1080p Look-Dev 定标闸门**：先渲 3 张原生 `1920×1080 / 20spp` 静帧验收金属字与碎地黑度，**严禁盲渲全片**。
5. **单进程串行渲染**：严格单 GPU 进程、`use_persistent_data = False`，局部微调仅用 `--ranges` 补渲。
6. **透明矢量副标 + FFmpeg 后期总装**：导出 `1920×1080` 2D 副标 PNG，执行超采样狠震、闪白、胶片颗粒与混音。
7. **终检出片**：核验帧完整性、`ffprobe` 规格、双 3×3 分镜图与 24fps CFR 音画同步对照。

---

## ⚠️ 素材与版权说明

- 本仓库 Release 中的示例成品视频仅用于展示本 Skill 的最终视觉与卡点效果；视频背景音乐与校徽素材仅作个人学习与作品演示用途，版权归原权利人所有。
- 使用本 Skill 复刻或创作新项目时，请自行准备拥有使用授权的音乐、字体与品牌视觉素材。

## 📄 开源协议

本仓库中的所有技能规范、文档、辅助脚本与渲染模板均采用 [MIT License](./LICENSE) 开源，欢迎自由使用、修改与二次创作。
