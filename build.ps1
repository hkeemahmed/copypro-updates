# Builds dist\CopyPro (then compile installer\CopyPro.iss with Inno Setup).
# Usage: powershell -File build.ps1 [-Dist <folder>]
param([string]$Dist = "$PSScriptRoot\dist")
$ErrorActionPreference = "Stop"
$work = Join-Path $env:TEMP "copypro-build"

# one version everywhere: the app reports VERSION (updates compare it), the installer is named by AppVersion
$appVer = [regex]::Match((Get-Content "$PSScriptRoot\app.py" -Raw), 'VERSION = "([\d.]+)"').Groups[1].Value
$issVer = [regex]::Match((Get-Content "$PSScriptRoot\installer\CopyPro.iss" -Raw -Encoding UTF8), '#define AppVersion "([\d.]+)"').Groups[1].Value
if (-not $appVer -or $appVer -ne $issVer) { throw "Version mismatch: app.py VERSION=$appVer, CopyPro.iss AppVersion=$issVer" }

# PyMuPDF's optional AI layout add-on (onnxruntime, lxml, ...) is never used (see core/__init__.py): keep it out.
python -m PyInstaller "$PSScriptRoot\app.py" --name CopyPro --noconfirm --windowed --onedir `
    --icon "$PSScriptRoot\web\icon.ico" --add-data "$PSScriptRoot\web;web" --add-data "$PSScriptRoot\models;models" `
    --exclude-module onnxruntime --exclude-module pymupdf.layout --exclude-module pymupdf4llm `
    --exclude-module lxml --exclude-module cryptography `
    --hidden-import pillow_heif `
    --distpath $Dist --workpath $work --specpath $work
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

# OpenCV's video/FFmpeg plugin (~30 MB) is only loaded for video; «الهويات» uses still images only.
Get-ChildItem "$Dist\CopyPro\_internal\cv2" -Filter "opencv_videoio_ffmpeg*.dll" | Remove-Item
# PyMuPDF's hook still copies the add-on's model files (~49 MB) as data; nothing loads them.
Remove-Item "$Dist\CopyPro\_internal\pymupdf\layout" -Recurse -Force -ErrorAction SilentlyContinue
# link-time files PyMuPDF ships for C++ developers (import library and headers): never loaded at run time
Get-ChildItem "$Dist\CopyPro\_internal\pymupdf" -Recurse -Include *.lib, *.h | Remove-Item -Force
"Built: $Dist\CopyPro  ($([math]::Round((Get-ChildItem "$Dist\CopyPro" -Recurse | Measure-Object Length -Sum).Sum / 1MB)) MB)"
