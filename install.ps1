# Amerika Prodakshn — Windows o'rnatuvchi (bir marta ishga tushiriladi)
# Ishga tushirish:  powershell -ExecutionPolicy Bypass -File install.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Have($c) { $null -ne (Get-Command $c -ErrorAction SilentlyContinue) }
function RefreshPath {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")
}
function Step($t) { Write-Host "`n=== $t ===" -ForegroundColor Yellow }

Step "1/5 FFmpeg (video dvigateli)"
if (-not (Have ffmpeg)) {
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
    RefreshPath
}
if (-not (Have ffmpeg)) { throw "FFmpeg o'rnatilmadi. Terminalni yopib-ochib, qayta ishga tushiring." }
ffmpeg -hide_banner -version | Select-Object -First 1

Step "2/5 Python"
if (-not (Have py)) {
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    RefreshPath
}
if (-not (Have py)) { throw "Python o'rnatilmadi. Terminalni yopib-ochib, qayta ishga tushiring." }
py -3 --version

Step "3/5 Kutubxonalar (virtual muhit .venv)"
if (-not (Test-Path ".venv\Scripts\python.exe")) { py -3 -m venv .venv }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r requirements.txt --quiet
Write-Host "Subtitr uchun faster-whisper o'rnatilmoqda (bir necha daqiqa)..."
& $py -m pip install faster-whisper --quiet

Step "4/5 Sozlash: papkalar, LUT ranglar, ovoz effektlari"
& $py -m amerika sozla

Step "5/5 Ish stolida yorliqlar"
$desk = [Environment]::GetFolderPath("Desktop")
$sh = New-Object -ComObject WScript.Shell
$l = $sh.CreateShortcut((Join-Path $desk "AMERIKA MONTAJ.lnk"))
$l.TargetPath = Join-Path $PSScriptRoot "MONTAJ.bat"
$l.WorkingDirectory = $PSScriptRoot
$l.Save()
$l = $sh.CreateShortcut((Join-Path $desk "01_YUKLASH (videolar).lnk"))
$l.TargetPath = Join-Path $PSScriptRoot "ish\01_YUKLASH"
$l.Save()
$l = $sh.CreateShortcut((Join-Path $desk "MUSIQA (royalty-free).lnk"))
$l.TargetPath = Join-Path $PSScriptRoot "ish\MUSIQA"
$l.Save()

Write-Host "`nTAYYOR!" -ForegroundColor Green
Write-Host "1) ish\MUSIQA\energetic | cinematic | country | calm  papkalariga musiqa qo'ying"
Write-Host "2) Videolarni ish\01_YUKLASH ichiga papka qilib tashlang"
Write-Host "3) Ish stolidagi 'AMERIKA MONTAJ' ni bosing"
