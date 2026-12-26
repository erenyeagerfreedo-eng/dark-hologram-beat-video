# 16 条实战血泪避坑指南（症状 → 根因 → 精确解法）

以下每一条均来自本项目从 v1 → v4.0 真实踩坑与返工实测：

| # | 症状 | 根因 | 精确解法 |
| :--- | :--- | :--- | :--- |
| 1 | **3D 字体像“泡沫块加荧光”，毫无大片质感** | `make_hero_title_mat` 整面均匀奶油黄自发光（`emit=2.9`）+ `Metallic=0`，把所有立体倒角明暗冲平 | 改用**暗黑拉丝黑曜钛金**（`Metallic=0.96`, `face_emit=0.22–0.34`）+ **`ShaderNodeBevel`** 锋利炽金棱边（`edge_emit=7.8–8.8`, `bevel_res=4`） |
| 2 | **金属材质和黑曜石一片死黑发瘪** | 纯黑世界 `(0,0,0)` 没有任何可供反射的高光环境 | 使用 `Light Path (Is Glossy / Transmission Ray)` 构建**隐形冷暖棚拍反射灯带**（镜头直看仍 100% 纯黑） |
| 3 | **暗黑地板被反射灯带照成灰水泥色** | `bg_ref.Strength=4.2` + 地板 `Coat=0.18, Spec=0.26, Metallic=0.22` | 压低 `bg_ref.Strength=2.4`，地板压至 **`Base=(0.0001,0.0001,0.0002), Metallic=0.03, Spec=0.05, Coat=0.02, Roughness=0.48–0.70`** |
| 4 | **掀起的巨型地砖翻面时像淡黄色平贴片** | 大板材质底面发光 `under = max(0,-N.Z)` 权过高（`0.18 × 8.5`） | 将 `under` 上限压到 **`<= 0.025`**，只留撕裂棱边的锋利熔金火线 |
| 5 | **碎地只有小点点，没有“把地面震碎”的冲击力** | 只有单一尺寸火星粒，且拉伸过粗（`3.8×`）像米粒 | 上**四级多尺度碎地系统**（大板 + 重型飞石 + 细长尖角碎渣 + 针尖火星 `stretch_z=1.7`） |
| 6 | **多笔画中文字看起来发碎、发糊** | 套用了太透的水晶材质（`core_opacity=0.20`），笔画前后互透叠影 | **中文字改用偏实的黑曜钛金（`face_emit=0.34`）**；仅英文 `A+`/数字/镂空校徽用能量水晶（`core_opacity=0.34`） |
| 7 | **卡点总是系统性晚 3～5 帧（`100–212ms`）** | 粗窗口低频能量检测（`35–165Hz`, `2048` 采样）抓到的是贝斯尾峰而非鼓点起振瞬间，且缺提前量 | 改用 `extract_beat_clock.py` 5ms 宽带瞬态通量拟合恒定周期 `P/phi`，并统一触发于 **`beat_t(m) - 0.020`** |
| 8 | **左右对照视频音画越播越错位，或帧率变成 `1000000/1`** | 原视频容器自带音频 `start_time` 偏移（如 `talent.mp4` 为 `+0.1837s`）；`hstack` 未显式定帧率 | 对照命令给原视频加 `-ss (t_start + audio_offset)`，两路与输出均显式加 **`fps=24` 与 `-r 24`** |
| 9 | **切入下一幕（如地球）头几帧仍叠着上一段大板** | `is_slab_window` 收尾时间多留了 `+0.15s` | 严格将上一镜大板/飞石/火星窗口收口至 **`cut_time - PRE_LEAD - 0.005`** |
| 10 | **小号 3D 副标发糊、落版校训被飞溅火星遮挡** | Cycles 降噪与景深会糊掉小号 3D 字；贴地火星冲过高 | 小号副标全改 **Edge/Chrome Headless 导出的 `1920×1080` 透明矢量 PNG**；落版文字略抬高并在前方区域压低粒子 `vel.z` |
| 11 | **前景焦外光斑变成难看的硬白六边形** | 用了 `subdivisions=1` 二十面体且 `strength=6.5` 过亮 | 改用 `subdivisions=2` 平滑球、半径 `0.009–0.022`、强度 `2.0`、`f/2.2` |
| 12 | **金属钢带上出现方形/圆形大白块反光穿帮** | 把点/面光源正摆在光滑金属表面的镜面反射轴上 | 移开光源到侧后方，或用哑光深色金属（`Roughness=0.56, Spec=0.16`） |
| 13 | **AMD 核显 Cycles HIP 多帧渲染中途崩溃** | `use_persistent_data = True` 或并发双开 Blender HIP 进程 | **强制 `sc.render.use_persistent_data = False`**，严格单进程串行渲染，绝不并发双开 |
| 14 | **FFmpeg 报 `Unrecognized option 'filter_complex_script'`** | **FFmpeg 9.x** 将该参数改为 `-/filter_complex <file>` | 用 `post_assemble_template.ps1` 自动探测 FFmpeg 主版本：`≥9` 用 `-/filter_complex`，`6–8` 用 `-filter_complex_script` |
| 15 | **Edge Headless 导出透明 PNG 失败（`Failed to claim pipe`）** | 默认浏览器 profile 已被桌面 Edge 占用 | 必传独立临时 **`--user-data-dir=<temp>`** 并确保含空格路径加引号 |
| 16 | **Blender 隐藏父级 Empty 但子物体仍渲染 / `Lensdist` 报错** | `hide_render` 不继承子物体；Blender 4.2 修改了 `Lensdist` 插槽 | 统一递归调用 `kf_tree(root, frame, hide)`；`CompositorNodeLensdist` 用 `inputs[1]=Distort, inputs[2]=Dispersion` |
