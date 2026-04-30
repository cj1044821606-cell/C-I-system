$ErrorActionPreference = 'Stop'

$workspace = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $workspace 'backend'
$frontendDir = Join-Path $workspace 'frontend'
$packageRoot = Join-Path $workspace 'dist'
$packageDir = Join-Path $packageRoot 'C&I Solution System Portable'
$exeName = 'CISolutionSystem'
$pyInstallerDist = Join-Path $packageRoot $exeName
$frontendDist = Join-Path $frontendDir 'dist'
$templateDir = Join-Path $workspace 'templates'
$playwrightRoot = Join-Path $env:USERPROFILE 'AppData\\Local\\ms-playwright'
$portableBrowserDir = Join-Path $packageDir 'playwright-browsers\\chromium'

Write-Host 'Building frontend dist...' -ForegroundColor Cyan
Push-Location $frontendDir
try {
  & npm.cmd run build
}
finally {
  Pop-Location
}

Write-Host 'Cleaning previous portable package...' -ForegroundColor Cyan
Remove-Item $pyInstallerDist -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item $packageDir -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $packageRoot | Out-Null

Write-Host 'Building backend launcher exe with PyInstaller...' -ForegroundColor Cyan
Push-Location $backendDir
try {
  & uv run --with pyinstaller pyinstaller `
    --noconfirm `
    --clean `
    --onedir `
    --name $exeName `
    --distpath $packageRoot `
    --workpath (Join-Path $packageRoot 'build') `
    --specpath $packageRoot `
    --paths $backendDir `
    --collect-all playwright `
    --collect-all openpyxl `
    --collect-all uvicorn `
    --collect-all fastapi `
    --collect-all starlette `
    (Join-Path $backendDir 'launch_app.py')
}
finally {
  Pop-Location
}

Rename-Item -Path $pyInstallerDist -NewName (Split-Path $packageDir -Leaf)

Write-Host 'Copying frontend dist, templates, and runtime folders...' -ForegroundColor Cyan
Copy-Item $frontendDist -Destination (Join-Path $packageDir 'frontend_dist') -Recurse -Force
Copy-Item $templateDir -Destination (Join-Path $packageDir 'templates') -Recurse -Force
New-Item -ItemType Directory -Force -Path (Join-Path $packageDir 'runs') | Out-Null

$chromiumCandidate = Get-ChildItem $playwrightRoot -Directory -Filter 'chromium-*' |
  Sort-Object Name -Descending |
  Select-Object -First 1
if (-not $chromiumCandidate) {
  throw 'No Playwright Chromium browser was found under Local\\ms-playwright.'
}
Copy-Item (Join-Path $chromiumCandidate.FullName 'chrome-win64') -Destination $portableBrowserDir -Recurse -Force

$launcherPath = Join-Path $packageDir 'Start C&I Solution System.cmd'
@"
@echo off
cd /d "%~dp0"
start "" "%~dp0$exeName.exe"
"@ | Set-Content -Path $launcherPath -Encoding ASCII

$readmePath = Join-Path $packageDir 'README.txt'
@"
C&I 方案系统便携版

1. 直接双击 “启动 C&I 方案系统.cmd”
2. 程序会自动启动本地服务并打开浏览器
3. 浏览器地址固定为 http://127.0.0.1:8000
4. 运行数据会保存在当前目录下的 runs 和 app.db

注意：
- 首次启动如果杀毒软件询问，请允许程序运行
- 请不要删除 templates、frontend_dist、playwright-browsers、_internal 这些目录
"@ | Set-Content -Path $readmePath -Encoding UTF8

$zipPath = Join-Path $packageRoot 'C&I Solution System Portable.zip'
if (Test-Path $zipPath) {
  Remove-Item $zipPath -Force
}

Write-Host 'Creating zip archive...' -ForegroundColor Cyan
Compress-Archive -Path $packageDir -DestinationPath $zipPath -Force

Write-Host "Portable package ready: $packageDir" -ForegroundColor Green
Write-Host "Zip archive ready: $zipPath" -ForegroundColor Green
