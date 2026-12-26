param(
    [string]$BlenderExe = 'blender',
    [string[]]$Scripts = @('scene_act_template.py'),
    [ValidateSet('lookdev','test','preview','hq')]
    [string]$Mode = 'lookdev',
    [string]$Engine = 'AUTO',
    [string]$Ranges = '',
    [int]$Only = 0,
    [string]$LogDir = '.\logs'
)
# Safe single-process serial Blender launcher (PowerShell 5.1 compatible).
# NEVER launch two GPU Blender processes simultaneously!
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

foreach ($py in $Scripts) {
    $stem = [System.IO.Path]::GetFileNameWithoutExtension($py)
    $log = Join-Path $LogDir "${stem}_${Mode}.log"
    $argsList = @('-b', '--python', $py, '--', "--$Mode", "--engine=$Engine")
    if ($Ranges -ne '') { $argsList += "--ranges=$Ranges" }
    if ($Only -gt 0)     { $argsList += "--only=$Only" }

    Write-Host "[RUN] $py ($Mode / $Engine) -> $log"
    & $BlenderExe @argsList > $log 2>&1
    Get-Content $log | Select-String '\[ENGINE|\[SAVED\]|\[LOOKDEV\]|\[TEST\]|\[RENDER\]|\[PATCH\]|\[DONE\]|Error|Exception|Traceback' | Select-Object -Last 20
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[FAIL] $py exited with code $LASTEXITCODE"
        exit $LASTEXITCODE
    }
}
Write-Host '[ALL_DONE]'
