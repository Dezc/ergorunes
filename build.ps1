# Construit l'exécutable partageable : dist\ErgoRunes-<version>.zip
# Usage : pwsh -NoProfile -File build.ps1
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { throw "venv absent : python -m venv .venv puis pip install -r requirements-build.txt" }
& $py -m pip install -q -r requirements-build.txt
if ($LASTEXITCODE) { throw 'pip a échoué' }

$version = (& $py -c "import ergorunes; print(ergorunes.__version__)").Trim()
$build = Join-Path $PSScriptRoot 'build'
$dist = Join-Path $PSScriptRoot 'dist'
New-Item -ItemType Directory -Force $build | Out-Null

# Icône de l'exe, dessinée comme celle de la zone de notification
$ico = Join-Path $build 'ergorunes.ico'
& $py -c "import sys; from ergorunes.tray import make_icon_image; make_icon_image(256).save(sys.argv[1], sizes=[(16,16),(32,32),(48,48),(64,64),(256,256)])" $ico
if ($LASTEXITCODE) { throw 'icône' }

& $py -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name ErgoRunes --icon $ico `
    --distpath (Join-Path $build 'out') --workpath (Join-Path $build 'work') --specpath $build `
    --paths $PSScriptRoot `
    --collect-submodules winrt `
    --hidden-import pystray._win32 `
    packaging\entry.py
if ($LASTEXITCODE) { throw 'PyInstaller a échoué' }

$app = Join-Path $build 'out\ErgoRunes'
# config.json par défaut (ligue et zone en auto, Ctrl+E) et notice pour les amis
& $py -c "import json, sys; from ergorunes.config import DEFAULTS; open(sys.argv[1], 'w', encoding='utf-8').write(json.dumps(DEFAULTS, indent=2, ensure_ascii=False) + '\n')" (Join-Path $app 'config.json')
Copy-Item packaging\LISEZMOI.txt $app

New-Item -ItemType Directory -Force $dist | Out-Null
$zip = Join-Path $dist "ErgoRunes-$version.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $app -DestinationPath $zip -CompressionLevel Optimal
$size = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "OK : $zip ($size Mo)"
