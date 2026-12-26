# 电影级 Cycles 着色器、四级碎地物理与构图配方

全部数值均经过 `SDU_SoftwarePark_Math_v4_1080p_Master.mp4` 原生 `1920×1080` 定标与全片 836 帧实战验证，可直接对应 [cinema_lookdev_lib.py](../templates/cinema_lookdev_lib.py)。

## 1. 隐形冷暖棚拍反射世界（`setup_studio_reflection_world`）

- **问题**：纯黑世界 `(0,0,0)` 中没有可供反射的高光，高金属度材质会一片死黑发瘪。
- **配方**：
  - 使用 `ShaderNodeLightPath`：`Fac = Maximum(Is Glossy Ray, Is Transmission Ray)`；
  - 镜头直看与漫反射通道（`Fac=0`）：纯黑深渊 `Color = (0.0002, 0.0003, 0.0006), Strength = 1.0`；
  - 镜面/透射反射通道（`Fac=1`）：旋转 `(0.35, -0.25, 0.45)` 的程序化三组灯带叠加：
    1. 暖金软箱带：`Wave(Y, scale=1.6)` → Ramp `0.72..0.94` → `(1.0, 0.74, 0.32)`；
    2. 冷青轮廓带：`Wave(X, scale=1.2)` → Ramp `0.80..0.97` → `(0.28, 0.76, 1.0)`；
    3. 地平线金带：`abs(Generated.Z - 0.18) < 0.06` → `(1.0, 0.86, 0.48)`；
  - **`bg_ref.Strength = 2.4`**（不要超过 `3.0`，否则会抬灰暗黑地面）。

## 2. 黑曜钛金英雄大字（彻底消灭“泡沫块加荧光”）

- **禁止**：整面均匀自发光哑光漆（`Metallic=0`, 整面奶油黄 `Emission=2.9`）——会把所有倒角明暗冲平，看起来像通电泡沫块！
- **标准配方（`make_obsidian_metal_title_mat`）**：
  - `Principled BSDF`：`Metallic = 0.96`, `IOR = 1.60`, `Coat Weight = 0.45`, `Coat Roughness = 0.10`；
  - 底色按主题色调微偏暗黑：
    - 黑金：`base=(0.022, 0.017, 0.011)`, `edge=(1.0, 0.72, 0.16)`, `hot=(1.0, 0.95, 0.68)`
    - 红金：`base=(0.022, 0.008, 0.006)`, `edge=(1.0, 0.30, 0.10)`, `hot=(1.0, 0.80, 0.44)`
    - 翡翠金：`base=(0.009, 0.020, 0.016)`, `edge=(0.18, 0.96, 0.66)`, `hot=(0.86, 1.0, 0.92)`
  - 横向拉丝：`Mapping(Scale=(18.0, 2.2, 18.0))` → `Noise(4.5, Detail=10, Rough=0.68)` → `Roughness` `0.12..0.28` + `Bump(Strength=0.14, Distance=0.012)`；
  - **零伪影倒角棱边**：`1.0 - Dot(Geometry.Normal, ShaderNodeBevel(samples=4, Radius=0.042–0.048).Normal)` → `MapRange(0.015..0.22 -> 0..1)` → `Power(0.75)`，与 `LayerWeight(0.32).Facing^3.6 * 0.65` 取 `MAXIMUM`；
  - **`edge_emit = 7.8–8.8`**、**`face_emit = 0.22–0.34`**（仅够读出暗金属纹理，绝不泛白！）；
  - 3D 字体几何必设 **`bevel_res = 4`**；居中特写配斜向窄长 `AREA` 灯（`shape='RECTANGLE', size=1.8, size_y=7.0, energy=2600`）从左向右扫过字面。

## 3. 深暗能量水晶字 / 巨型数字 / 镂空校徽（`make_energy_crystal_title_mat`）

- 适用：**英文 `A+`、编号 `01..07`、3D 镂空校徽/Logo**（**注意**：多笔画中文字请用偏实的黑曜钛金 `face_emit=0.34`，避免极透水晶互相穿插显碎！）。
- 配方：`Transparent BSDF` + `MixShader` + `AddShader(Principled[Base=dark, Metallic=0.85, Roughness=0.14, Coat=0.45], Emission)`：
  - 内部星尘：`Voronoi(F1, Scale=48.0)` 映射到 `0..0.22`；
  - 棱边：`Bevel(Radius=0.040)` + `LayerWeight(0.36).Facing^2.6`；
  - `core_opacity = 0.30–0.36`, `rim_emit = 7.4–8.6`。

## 4. 光学能量丝（`make_optical_filament_mat`）

- 适用：DNA 双螺旋、心电尖峰、坐标轴、马鞍面网格、洛伦兹混沌双蝶翼、神环、神经根系、RGB 激光刃、轨道环。
- 配方：`Transparent BSDF` + `Emission`，因子 `base_op (0.22–0.34) + LayerWeight(0.42).Facing^1.6`，叠 `Wave(DIAGONAL, scale=1.6–2.8)` 起伏 `0.55..1.55`。
- **亮度层级铁律**：背景装饰丝（洛伦兹/正二十面体/神环）强度压在英雄主体的 **30–40%**，绝不抢戏！

## 5. 双层熔裂极深黑曜玄武岩地板（`make_wide_pulse_ground_mat`）

- **`Base Color = (0.0001, 0.0001, 0.0002)`**、`Metallic = 0.03`、`Specular IOR Level = 0.05`、`Coat Weight = 0.02`、`Roughness = 0.48–0.70`（彻底消灭灰水泥反光！）；
- 扭曲 Voronoi 地缝（`vor_scale=0.36`, `radial_fade=14.5`）：
  - 白金炽热细芯（`0.000..0.008`）；
  - 暖色熔岩边晕（`0.000..0.026`，权重 `0.55`）；
  - 反向深沟凹凸（`Bump Strength=0.88, Distance=0.18`）；
- 每记重鼓触发一道 `0.40s` 内从 `0.5m` 扫至 `14.7m` 的径向冲击亮波。

## 6. 四级多尺度碎地物理粒子系统

| 层级 | 内容 | 数量与尺寸 | 动力学与关键防穿帮参数 |
| :--- | :--- | :--- | :--- |
| **Tier 1** | 掀裂巨型玄武岩地砖大板 | `26–34` 块，半径 `0.60–1.32m`，厚 `0.16–0.28m` | 鼓点 `0.06s` 内掀翻 `18°–46°` 抬升 `0.18–0.58m`，`0.42s` 回落；**`under <= 0.025`**（防翻面变平黄贴片！）；避让正中相机通道（`-0.72π .. -0.28π`）；切离地面镜头前提前 `0.005s` 收口隐藏 |
| **Tier 2** | 重型尖锐黑曜飞石 | 每拍 `20–28` 块，尺寸 `0.20–0.52m` | `g=32`, `life=0.45s`；暗黑岩面 `Base=(0.003,0.003,0.004)` + `Bevel(0.028)` 锋利金边 `rim_emit=5.2` |
| **Tier 3** | 高速尖角碎渣 | 每拍 `40–58` 块，尺寸 `0.065–0.175m` | 细长比例 `aspect=(1.35, 0.55, 0.42)`，`g=34`, 宽扇面飞散 |
| **Tier 4** | 极细针尖火星与石尘 | 每拍 `140–210` 颗，半径 `0.007–0.021m` | **`stretch_z=1.7`**（配合快门模糊，告别粗短米粒！）；`g=36`, `life=0.40s`；落版小字前方局部压低 `vel.z` 避让文字 |

## 7. 三层轨道能量星球（高潮复用模板）

1. **核心球**：深黑镜面海洋（`Roughness=0.18, Metallic=0.35, Coat=0.75`）vs 暗黑粗糙大陆（`Roughness=0.68`），仅**极细海岸线（`0.014`）+ 点状城市光团（`0.68..0.82`）+ 极细路网（`0.012`）**发光；
2. **云层壳**（`r=1.016`）：独立更快自转，最大不透明度 **`0.34`**；
3. **大气边壳**（`r=1.040`）：`LayerWeight.Facing^6.2` 锐利辉光边 + 2 道倾斜极细黄金轨道环（光学能量丝）。

## 8. 合成器光学与 FFmpeg 电影收尾

- **Blender 合成器**：`RLayers → FOG_GLOW(1.85, mix=-0.62, size=8) → FOG_GLOW(5.5, mix=-0.72, size=6) → STREAKS(streaks=2, angle_offset=0, fade=0.88, color_mod=0.18, threshold=5.2, mix=-0.76) → Lensdist(inputs[1]=-0.022, inputs[2]=节拍色散)`。
- **前景焦外金尘**：必须用 `subdivisions=2` 柔球、半径 `0.009–0.022`、强度 `2.0`、`aperture_fstop=2.2`（避免强光硬六边形！）。
- **FFmpeg 后期链路**：
  1. `scale=2160:1215:flags=lanczos` → 节拍狠震 `crop=1920:1080`（峰值 `69/84px`、重拍 `51/69px`、常规 `36/51px`；开篇跳灯阶段仅微震 `14/18px` 且不闪白）；
  2. `unsharp=5:5:0.45:3:3:0.0`；
  3. `curves=master='0/0 0.14/0.11 0.50/0.51 0.86/0.92 1/1'`；
  4. `eq=brightness='<flash_expr>':eval=frame`（峰值 `0.26–0.28`, 重拍 `0.15`, 常规 `0.08`, 衰减 `exp(-30*dt)`）；
  5. `noise=alls=3:allf=t`（极细动态 35mm 胶片颗粒）；
  6. 叠原生 `1920×1080` 透明 RGBA 2D 副标 PNG；
  7. 原版 `bgm_master.wav` + 高通爆破 SFX（`highpass=f=200–260`）+ `alimiter=limit=0.95`，`-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart`。

## 9. 构图与 3 段色彩弧线原则

- **三段主色递进**（以高校宣讲为例）：开篇冰蓝抽签 → 锁定/落字红金 → 展示段琥珀/冰青/翡翠绿 → 高潮黑金 / 蓝金→翡翠鎏金 → 落版回归红金。
- **居中大字绝对净空**：所有居中标题与 4 连快闪镜头背后**禁放**莫比乌斯/洛伦兹杂线；左右大字按相机距离透视锁边距，确保满幅 `±84px` 震屏峰值下绝不切边。
