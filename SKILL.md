---
name: dark-hologram-beat-video
description: >-
  End-to-end production workflow, Cinema Look-Dev shaders, 4-tier ground-shatter
  physics, constant beat master-clock extraction, transparent 2D vector subtitles,
  and FFmpeg 1080p film-finishing pipeline for high-impact dark holographic
  energy-particle beat-synced promotional videos (university/campus intros,
  flagship major reveals, product launches, club/event trailers) using Blender
  4.2+ Cycles + Edge/Chrome Headless + FFmpeg. Use this skill whenever the user
  wants to create, replicate, upgrade, or troubleshoot a dark sci-fi / metallic /
  neon-energy beat-locked 3D promotional video with ground shattering, camera
  shake, and hero 3D typography.
---

# Dark Hologram Beat-Synced 3D Video (`dark-hologram-beat-video`)

Produce blockbuster-quality, style-unified **dark holographic energy-particle beat-synced promotional videos** (`1920×1080`, `24fps`, H.264 `yuv420p` + AAC `48kHz` stereo) with **exact millisecond beat-lock**, **brushed obsidian-titanium 3D typography**, **4-tier multi-scale ground shattering**, and **zero cheap neon/foam look**.

## Core Architecture (Road-1 — Proven Best Approach)

Do **not** mix photorealistic AI-generated videos/images with stylized dark holographic 3D (severe art-style clash), and do **not** render tiny white subtitles inside 3D (blurry under DoF/denoising). Split responsibilities strictly:

1. **Blender 4.2+ Cycles** → All 3D scenes, hero objects, giant centered metallic titles, giant numerals, 3D emblems, 4-tier ground-shatter physics, invisible studio reflections, anamorphic horizontal `STREAKS` flare.
2. **Edge / Chrome Headless** → Only small crisp white/gold 2D transparent vector PNG subtitles, top tags, and English footers (`1920×1080`, RGBA).
3. **FFmpeg 6–9** → Supersampled beat-locked shake (`2160×1215 → 1920×1080`), impact white flashes, subtle sharpening (`unsharp`), filmic S-curve (`curves`), fine dynamic 35mm film grain (`noise`), 2D subtitle overlays, original audio + high-passed impact SFX.

## Required Reference Reading (Progressive Disclosure)

- Before installing or diagnosing tools: [prerequisites-and-setup.md](./references/prerequisites-and-setup.md)
- Before building shaders, lighting, titles, or shatter physics: [shaders-and-physics-recipes.md](./references/shaders-and-physics-recipes.md)
- Whenever look-dev looks cheap, gray, blurry, or off-beat: [pitfalls-and-troubleshooting.md](./references/pitfalls-and-troubleshooting.md)

## 7-Step End-to-End Workflow & Mandatory Quality Gates

### Step 1 — Environment Preflight
Run the environment checker first to verify Blender (≥ 4.0, 4.2 LTS recommended), FFmpeg + ffprobe (note major version `≥ 9` uses `-/filter_complex` while `6–8` uses `-filter_complex_script`), headless Edge/Chrome, Python, and CJK fonts:

```bash
python scripts/check_env.py
```

Stop and install any missing required tool per [prerequisites-and-setup.md](./references/prerequisites-and-setup.md).

### Step 2 — Extract Audio & Lock Constant Beat Master Clock
Never use a coarse low-frequency (`35–165 Hz`, `2048`-sample) energy detector — it catches bass synth tails **`100–212 ms` (3–5 frames) late**. Always extract a 16-bit PCM WAV (`48kHz` stereo) and fit a **constant tempo grid** using broadband 5ms transient onset flux:

```bash
ffmpeg -y -i "<reference_video_or_music>" -vn -acodec pcm_s16le -ar 48000 -ac 2 work/bgm_master.wav
python scripts/extract_beat_clock.py --wav work/bgm_master.wav --ref-video "<reference_video>" --start-s 7.5 --out work/beat_clock.json
```

Record and lock:
- `BEAT_P` (period in seconds), `BEAT_PHI` (phase in seconds), and `PRE_LEAD = 0.020` (offsets 24fps quantization + AAC priming delay).
- Trigger **all** 3D camera punches, radial ground shockwaves, shatter jumps, and FFmpeg shake/flashes at `beat_t(m) - PRE_LEAD`.
- If comparing side-by-side against a reference video whose audio stream has a non-zero `start_time` offset (e.g. `+0.184s`), always pass `-ss (t_start + audio_offset)` to the reference input and force `fps=24` / `-r 24` on both sides.

### Step 3 — Lock Creative Blueprint Before Coding
Draft and confirm with the user before building scenes:
- **3-stage color arc** (e.g., Crimson-Gold Opening → Emerald-Cyan Showcase → Obsidian-Gold / Blue-Gold Climax → Crimson-Gold Finale).
- **Hard aesthetic rules**: Zero cheap humanoids/muscular figures, zero cheesy jagged lightning bolts, concrete 3D domain objects/interactions instead of static floating icons or flat bar charts, and strict **figure-ground separation** (empty pitch-black background behind centered hero headlines; wide side margins perspective-locked to camera distance).
- **Opening & climax rhythm**:
  - Opening draw: 2×5 emblem grid with **instant zero-smear spotlight jumps** (separate per-slot cones toggled with `CONSTANT` interpolation), target lock-in, 3-stage physical cracking, 3-frame anticipation squeeze, zero-delay 36-chunk Voronoi shatter.
  - Climax entrance: **3-cut buildup close-ups** → final close-up = **clean centered hero title** with diagonal `AREA` sweep light on pure black → **3-frame blackout** → nuclear **DROP** with 4-tier ground shatter.
  - Finale: clean drum-locked flash-cuts → 3D hollowed emblem + main title + motto kept **clear of rising sparks/slabs**.

### Step 4 — Copy Self-Contained Templates & Pass 3-Frame 1080p Look-Dev Gate
Copy these self-contained templates (zero external project imports) into your project's `work/build_blender/`:
- [cinema_lookdev_lib.py](./templates/cinema_lookdev_lib.py) (auto-detects `OPTIX/CUDA/HIP/METAL/CPU`, forces `use_persistent_data = False`)
- [scene_act_template.py](./templates/scene_act_template.py) (supports `--lookdev`, `--test`, `--preview`, `--hq`, `--ranges=a-b,c-d`)
- [render_runner_template.ps1](./templates/render_runner_template.ps1)

**MANDATORY GATE — NEVER start a 30–60 minute full render blind!**
Always render **3 native `1920×1080`, `20 samples` Look-Dev stills** (`~40–70s` total) first:
1. Hero close-up title (verify brushed obsidian-titanium + razor `ShaderNodeBevel` gold edge — **ZERO styrofoam glow**).
2. Peak DROP ground-shatter shot (verify pitch-black basalt cracks + all 4 shatter tiers with **NO gray floor** and **NO flat bright-white slab undersides**).
3. Climax wide/lockup shot (verify figure-ground separation, optical filaments, and subtle anamorphic `STREAKS`).

Inspect every still at high resolution and get explicit user approval before full-sequence rendering.

### Step 5 — Single-Process Serial Act Rendering (With Incremental Patch Support)
- **Never** launch two GPU Blender processes concurrently.
- Always keep `sc.render.use_persistent_data = False` (critical for AMD HIP / long batch stability).
- Render Acts serially at `1280×720`, `12–14 samples` + OpenImageDenoise (`adaptive_threshold = 0.055`), saving to separate versioned directories (never overwrite previous master frames).
- When fixing tiny framing/timing issues after review, **only re-render affected frames** with `--ranges=618-636,800-836`.

### Step 6 — Export 1080p 2D Vector Subtitles & Run FFmpeg Film Finishing
1. Create a subtitle spec JSON and batch-export crisp `1920×1080` transparent RGBA PNGs using headless Edge/Chrome (isolated temp `--user-data-dir` avoids browser profile pipe locks):

```bash
python scripts/render_2d_subtitles.py --spec work/subtitles.json --out-dir work/subs
```

2. Customize and run [post_assemble_template.ps1](./templates/post_assemble_template.ps1):
   - Auto-detects FFmpeg major version (`-/filter_complex` for FFmpeg ≥ 9, `-filter_complex_script` for FFmpeg 6–8) so Windows command-line length limits never trigger.
   - Verifies exact frame count and zero tiny/corrupt frames before encoding.
   - Applies `scale=2160:1215:flags=lanczos` → beat-locked `crop=1920:1080` shake → `unsharp=5:5:0.45:3:3:0.0` → filmic S-curve → beat flashes (disabled during opening spotlight draw jumps!) → dynamic 35mm grain (`noise=alls=3:allf=t`) → 2D subtitles → original BGM + high-passed impact SFX + `alimiter=limit=0.95`.
   - Outputs final `1920×1080` master MP4, `24fps CFR` side-by-side comparison MP4, and two `3×3` QA contact sheets.

### Step 7 — Mandatory Final QA Verification
Do not declare completion until **all** pass:
1. Frame integrity: exact expected frame count, `0` missing, `0` files `< 1 KB`.
2. `ffprobe` confirms `1920×1080`, `24/1 fps`, H.264 `yuv420p`, AAC `48000 Hz` stereo, exact target duration.
3. High-resolution visual inspection of both `3×3` QA sheets (no clipping at peak shake, no stray slabs crossing cut boundaries, no sparks blocking small motto/subtitle text, clean CJK legibility).
4. Full video+audio review of master (or lightweight 720p review proxy if master exceeds viewer size cap) plus side-by-side CFR 24fps comparison against reference.

## Quick Verification Checklist
- [ ] `scripts/check_env.py` reports all required tools green
- [ ] `beat_clock.json` residual jitter within `±5ms` across the track
- [ ] 3 native `1920×1080` Look-Dev stills approved before long render
- [ ] `use_persistent_data = False` verified in every scene script
- [ ] Hero CJK titles use brushed dark obsidian-titanium (`face_emit 0.22–0.34`), NOT flat cream glow and NOT overly transparent crystal
- [ ] Ground floor is pitch-black obsidian (`Base 0.0001`, `Spec 0.05`, `Coat 0.02`); heaving slabs have `under <= 0.025`
- [ ] Every subtitle PNG validated by `ffprobe` as `1920,1080`
- [ ] Side-by-side compare video explicitly sets `fps=24` and `-r 24`
