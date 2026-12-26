param(
    [string]$FfmpegExe = 'ffmpeg',
    [string]$FfprobeExe = 'ffprobe',
    [string]$FramesDir = '.\frames_all',
    [string]$BgmWav = '.\work\bgm_master.wav',
    [string]$RefVideo = '',
    [double]$RefSeekOffset = 0.0,
    [string]$OutMp4 = '.\Final_v4_1080p_Master.mp4',
    [string]$CompareMp4 = '.\work\compare_ref_vs_final.mp4',
    [double]$Duration = 10.0,
    [int]$TotalFrames = 240,
    [double]$BeatP = 0.50700,
    [double]$BeatPhi = 0.3750,
    [double]$PreLead = 0.020,
    [int[]]$PeakBeats = @(0),
    [int[]]$HeavyBeats = @(1, 2)
)
# Universal FFmpeg native 1080p film-finishing template (PowerShell 5.1 compatible).
# Auto-detects FFmpeg >= 9 (`-/filter_complex`) vs FFmpeg 6-8 (`-filter_complex_script`).
$ErrorActionPreference = 'Stop'

# 1. Verify frame sequence integrity
$missing = @(); $tiny = @()
for ($i = 1; $i -le $TotalFrames; $i++) {
    $fp = Join-Path $FramesDir ('f_{0:D4}.png' -f $i)
    if (-not (Test-Path $fp)) { $missing += $i }
    elseif ((Get-Item $fp).Length -lt 1024) { $tiny += $i }
}
if ($missing.Count -gt 0 -or $tiny.Count -gt 0) {
    throw "Frame check failed: Missing=$($missing.Count) Tiny=$($tiny.Count)"
}
Write-Host "[OK] Verified $TotalFrames frames in $FramesDir"

# 2. Detect FFmpeg major version for filter script flag
$verLine = (& $FfmpegExe -version | Select-Object -First 1)
$major = 0
if ($verLine -match 'ffmpeg version\s+(\d+)\.') { $major = [int]$Matches[1] }
$fcFlag = if ($major -ge 9) { '-/filter_complex' } else { '-filter_complex_script' }
Write-Host "[FFMPEG] major=$major -> using $fcFlag"

# 3. Build constant beat master-clock shake & white-flash expressions
$dxTerms = @(); $dyTerms = @(); $brTerms = @()
$m = 0
while ($true) {
    $bt = $BeatPhi + $m * $BeatP
    if ($bt -gt $Duration) { break }
    $t0 = [math]::Round([math]::Max(0.0, $bt - $PreLead), 3)
    if ($m -in $PeakBeats)       { $ax = 69; $ay = 84; $d = 0.24; $br = 0.26 }
    elseif ($m -in $HeavyBeats)  { $ax = 51; $ay = 69; $d = 0.19; $br = 0.15 }
    else                         { $ax = 36; $ay = 51; $d = 0.16; $br = 0.08 }
    $te = [math]::Round($t0 + $d, 3); $be = [math]::Round($t0 + 0.08, 3)
    $dxTerms += "if(between(t,$t0,$te),$ax*exp(-13*(t-$t0))*sin(100*(t-$t0)),0)"
    $dyTerms += "if(between(t,$t0,$te),$ay*exp(-12*(t-$t0))*cos(110*(t-$t0)),0)"
    $brTerms += "if(between(t,$t0,$be),$br*exp(-30*(t-$t0)),0)"
    $m++
}
$dxExpr = "clip(120+" + ($dxTerms -join '+') + ",0,240)"
$dyExpr = "clip(67+" + ($dyTerms -join '+') + ",0,135)"
$brExpr = if ($brTerms.Count -gt 0) { $brTerms -join '+' } else { '0' }

# Add your 2D transparent PNG subtitle overlays before [vout] as extra inputs (-i) if desired.
$fc = "[0:v]scale=2160:1215:flags=lanczos,crop=1920:1080:'$dxExpr':'$dyExpr'," +
      "unsharp=5:5:0.45:3:3:0.0," +
      "curves=master='0/0 0.14/0.11 0.50/0.51 0.86/0.92 1/1'," +
      "eq=brightness='$brExpr':eval=frame," +
      "noise=alls=3:allf=t[vout];" +
      "[1:a]atrim=0.0:$Duration,asetpts=PTS-STARTPTS,alimiter=limit=0.95[aout]"

$fcPath = [System.IO.Path]::ChangeExtension($OutMp4, '.filter.txt')
[System.IO.File]::WriteAllText($fcPath, $fc, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "[MUX] Encoding $OutMp4 ..."
& $FfmpegExe -hide_banner -loglevel warning -y -framerate 24 -i "$FramesDir\f_%04d.png" -i $BgmWav `
    $fcFlag $fcPath -map '[vout]' -map '[aout]' -t $Duration `
    -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart `
    -c:a aac -b:a 192k -ar 48000 -ac 2 $OutMp4
if ($LASTEXITCODE -ne 0) { throw "FFmpeg master encode failed ($LASTEXITCODE)" }

# 4. Optional CFR 24fps side-by-side comparison vs reference video (compensating audio start_time offset!)
if ($RefVideo -ne '' -and (Test-Path $RefVideo)) {
    Write-Host "[COMPARE] Encoding $CompareMp4 (seek offset +${RefSeekOffset}s)..."
    & $FfmpegExe -hide_banner -loglevel warning -y `
        -ss $RefSeekOffset -t $Duration -i $RefVideo -i $OutMp4 `
        -filter_complex "[0:v]fps=24,scale=960:540:flags=lanczos,drawtext=text='REFERENCE':x=18:y=16:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.6[vl];[1:v]fps=24,scale=960:540:flags=lanczos,drawtext=text='FINAL v4.0':x=18:y=16:fontsize=24:fontcolor=yellow:box=1:boxcolor=black@0.6[vr];[vl][vr]hstack=inputs=2,fps=24[vout]" `
        -map '[vout]' -map '1:a:0' -r 24 -t $Duration `
        -c:v libx264 -preset fast -crf 21 -pix_fmt yuv420p -movflags +faststart `
        -c:a copy $CompareMp4
}

& $FfprobeExe -v error -show_entries 'format=duration,size:stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels' -of default=noprint_wrappers=1 $OutMp4
Write-Host '[POST_DONE]'
