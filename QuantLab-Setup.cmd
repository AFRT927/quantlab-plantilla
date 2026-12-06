<# :
@echo off
rem ===== QuantLab - Instalar, actualizar o reparar (doble clic) =====
rem Archivo autocontenido: puede ejecutarse solo, en un PC vacio.
setlocal
set "QL_SELF=%~f0"
set "QL_ARGS=%*"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ([IO.File]::ReadAllText($env:QL_SELF))"
set "RC=%ERRORLEVEL%"
echo.
if not defined QL_NOPAUSE pause
exit /b %RC%
#>

# ============================================================================
#  QuantLab Setup - convergencia idempotente al estado deseado.
#  Instalar = actualizar = reparar.  Opciones: -repair  -quiet
#  Blindaje: el toolchain (uv, age, sops, Python) vive dentro de .tools\,
#  con versiones fijas verificadas por SHA256. No depende del PATH ni de
#  instalaciones del sistema que Windows Update pueda alterar.
# ============================================================================
[Console]::OutputEncoding = [Text.Encoding]::UTF8
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Continue'
$SetupVersion = '0.7.0'
$Repair = "$env:QL_ARGS" -match '(?i)repair'
$Quiet  = "$env:QL_ARGS" -match '(?i)quiet'

$StateDir = Join-Path $env:LOCALAPPDATA 'QuantLab'
New-Item -ItemType Directory -Force -Path (Join-Path $StateDir 'logs') | Out-Null
$LogFile = Join-Path $StateDir ('logs\setup-{0:yyyyMMdd-HHmmss}.log' -f (Get-Date))
Start-Transcript -Path $LogFile | Out-Null

function Step($t) { Write-Host "`n== $t ==" -ForegroundColor Cyan }
function Ok($t)   { Write-Host "  [ok] $t" -ForegroundColor Green }
function Warn($t) { Write-Host "  [aviso] $t" -ForegroundColor Yellow }
function Fail($t) { Write-Host "  [error] $t" -ForegroundColor Red; Stop-Transcript | Out-Null; exit 1 }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' +
              [Environment]::GetEnvironmentVariable('Path','User')
}
function Find-Git {
  Refresh-Path
  if (Get-Command git -ErrorAction SilentlyContinue) { return $true }
  # Si Windows o un instalador alteró el PATH, se busca en las rutas conocidas.
  foreach ($d in @("$env:ProgramFiles\Git\cmd", "${env:ProgramFiles(x86)}\Git\cmd", "$env:LOCALAPPDATA\Programs\Git\cmd")) {
    if (Test-Path (Join-Path $d 'git.exe')) { $env:Path = "$d;$env:Path"; return $true }
  }
  return $false
}

Write-Host "QuantLab Setup v$SetupVersion" -ForegroundColor White
Write-Host "Registro: $LogFile"

$StateFile = Join-Path $StateDir 'setup.json'
$State = @{ repo_url = ''; install_dir = '' }
if (Test-Path $StateFile) {
  $j = Get-Content $StateFile -Raw | ConvertFrom-Json
  $State.repo_url = "$($j.repo_url)"; $State.install_dir = "$($j.install_dir)"
}
$SelfHash = (Get-FileHash -LiteralPath $env:QL_SELF).Hash

# ---------- 1. Aplicaciones del sistema ----------
# Política de convivencia: lo que ya está instalado NO se toca (ni se reinstala ni se actualiza);
# esas apps se actualizan solas. Solo se instala lo que falta.
# La detección usa rutas conocidas y paquetes de la Store ANTES de winget, porque winget no
# siempre reconoce apps instaladas desde su web oficial.
$Packages = @(
  @{ id = 'Git.Git'; elevated = $true; detect = { Find-Git } },
  @{ id = 'Obsidian.Obsidian'; elevated = $false; detect = {
       (Test-Path "$env:LOCALAPPDATA\Programs\Obsidian\Obsidian.exe") -or
       (Test-Path "$env:ProgramFiles\Obsidian\Obsidian.exe") -or
       [bool](Get-AppxPackage -Name '*Obsidian*' -ErrorAction SilentlyContinue) } },
  @{ id = 'GitHub.GitHubDesktop'; elevated = $false; detect = {
       (Test-Path "$env:LOCALAPPDATA\GitHubDesktop\GitHubDesktop.exe") -or
       (Test-Path "$env:ProgramFiles\GitHub Desktop\GitHubDesktop.exe") } },
  @{ id = 'Anthropic.Claude'; elevated = $false; detect = {
       (Test-Path "$env:LOCALAPPDATA\AnthropicClaude\claude.exe") -or
       (Test-Path "$env:LOCALAPPDATA\Programs\Claude\Claude.exe") -or
       [bool](Get-AppxPackage -Name '*Claude*' -ErrorAction SilentlyContinue) } }
)
Step '1/6 Aplicaciones del sistema'
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
  try { Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe } catch {}
}
$HasWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)
$AdminCmds = @()
$lp = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -ErrorAction SilentlyContinue).LongPathsEnabled
if ($lp -ne 1) {
  Write-Host '  [ajustar] rutas largas de Windows (evita errores de rutas >260 caracteres)' -ForegroundColor Yellow
  $AdminCmds += "Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -Value 1 -Type DWord"
} else { Ok 'Rutas largas habilitadas' }

foreach ($p in $Packages) {
  $present = & $p.detect
  if (-not $present -and $HasWinget) {
    winget list --id $p.id -e --accept-source-agreements *> $null
    $present = ($LASTEXITCODE -eq 0)
  }
  if ($present) { Ok "$($p.id) (ya instalado, no se modifica)"; continue }
  if (-not $HasWinget) { Warn "Falta $($p.id) y winget no está disponible. Actualiza 'Instalador de aplicación' en Microsoft Store."; continue }
  $line = "winget install --id $($p.id) -e --silent --accept-source-agreements --accept-package-agreements"
  Write-Host "  [instalar] $($p.id)" -ForegroundColor Yellow
  if ($p.elevated) { $AdminCmds += $line } else { Invoke-Expression $line }
}
if ($AdminCmds.Count -gt 0) {
  Write-Host '  Windows pedirá permiso de administrador una sola vez.' -ForegroundColor Yellow
  $tmp = Join-Path $env:TEMP 'quantlab-admin.ps1'
  ($AdminCmds -join "`r`n") | Set-Content -Path $tmp -Encoding UTF8
  Start-Process powershell -Verb RunAs -Wait -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$tmp`""
  Remove-Item $tmp -ErrorAction SilentlyContinue
}
if (-not (Find-Git)) { Fail 'Git no está disponible. Revisa el registro y vuelve a ejecutar.' }
Ok 'Git disponible'

# ---------- 2. Repositorio ----------
# Regla (ADR-0022): la raíz del repositorio git ES la raíz del laboratorio (donde están AGENTS.md y lab.cmd).
Step '2/6 Repositorio'
function Is-LabRoot($d) {
  return ($d -and (Test-Path (Join-Path $d 'lab.cmd')) -and
          ((Test-Path (Join-Path $d 'AGENTS.md')) -or (Test-Path (Join-Path $d 'CLAUDE.md'))))
}
$NestedDoc = 'docs\migraciones\2026-12-03-raiz-del-repositorio.md'
$SelfDir = Split-Path -Parent $env:QL_SELF
if (Is-LabRoot $SelfDir) {
  $Root = $SelfDir
} elseif (Is-LabRoot $State.install_dir) {
  $Root = $State.install_dir
} else {
  $url = $State.repo_url
  if (-not $url) {
    if ($Quiet) { Fail 'No se conoce la URL del repositorio.' }
    $url = Read-Host '  URL de tu repo QuantLab en GitHub (https://github.com/usuario/quantlab.git)'
  }
  $Root = Join-Path $env:USERPROFILE 'QuantLab'
  Write-Host '  Clonando (la primera vez se abrirá el navegador para iniciar sesión en GitHub)...'
  git -c core.longpaths=true clone $url $Root
  if ($LASTEXITCODE -ne 0) { Fail 'No se pudo clonar el repositorio.' }
  if (-not (Is-LabRoot $Root)) {
    $inner = Get-ChildItem -Directory $Root | Where-Object { Is-LabRoot $_.FullName } | Select-Object -First 1
    if ($inner) {
      Fail "El repositorio tiene el laboratorio dentro de una subcarpeta ($($inner.Name)). La raíz del repositorio debe ser la raíz del laboratorio. Ver $NestedDoc en GitHub."
    }
    Fail 'El repositorio clonado no contiene un laboratorio QuantLab (falta AGENTS.md o lab.cmd en su raíz).'
  }
}
$State.install_dir = $Root
if ($env:OneDrive -and $Root.StartsWith($env:OneDrive, [StringComparison]::OrdinalIgnoreCase)) {
  Warn "QuantLab está dentro de OneDrive ($Root). La sincronización puede corromper entornos; muévelo a $env:USERPROFILE\QuantLab."
}
if (Test-Path (Join-Path $Root '.git')) {
  git -C $Root config core.longpaths true
  $remote = (git -C $Root remote get-url origin 2>$null)
  if ($remote) {
    $State.repo_url = "$remote"
    if (git -C $Root status --porcelain) {
      Warn 'Hay cambios sin guardar: no se descarga código nuevo. Haz commit con GitHub Desktop y vuelve a ejecutar.'
    } else {
      git -C $Root pull --ff-only
      if ($LASTEXITCODE -ne 0) { Warn 'No se pudo actualizar desde GitHub. Se continúa con la versión local.' }
      else { Ok 'Código al día con GitHub' }
    }
  } else { Warn 'El repo aún no está publicado en GitHub. Publícalo desde GitHub Desktop.' }
} else {
  $top = (git -C $Root rev-parse --show-toplevel 2>$null)
  if ($LASTEXITCODE -eq 0 -and $top) {
    Warn "ESTRUCTURA ANIDADA: el repositorio git empieza en '$top', no en la carpeta del laboratorio ('$Root')."
    Warn "Así no se reciben actualizaciones y el laboratorio no es portable. Corrígelo siguiendo $NestedDoc"
  } else {
    Warn "Esta carpeta aún no es un repo git. En GitHub Desktop: File > Add local repository y elige EXACTAMENTE esta carpeta ($Root), la que contiene AGENTS.md."
  }
}
$State | ConvertTo-Json | Set-Content -Path $StateFile -Encoding UTF8

$RepoSetup = Join-Path $Root 'QuantLab-Setup.cmd'
if ((Test-Path $RepoSetup) -and ((Get-FileHash -LiteralPath $RepoSetup).Hash -ne $SelfHash)) {
  Write-Host '  El instalador cambió; continuando con la versión nueva...' -ForegroundColor Yellow
  Stop-Transcript | Out-Null
  $env:QL_NOPAUSE = '1'
  & cmd /c "`"$RepoSetup`" $env:QL_ARGS"
  exit $LASTEXITCODE
}

# ---------- 3. Toolchain hermético (verificado por SHA256) ----------
Step '3/6 Toolchain'
$Tools = Join-Path $Root '.tools'
$Bin = Join-Path $Tools 'bin'; $Dl = Join-Path $Tools 'dl'; $Stamps = Join-Path $Tools 'stamps'
New-Item -ItemType Directory -Force -Path $Bin, $Dl, $Stamps | Out-Null
$TC = Get-Content (Join-Path $Root 'toolchain.json') -Raw | ConvertFrom-Json
foreach ($prop in $TC.tools.PSObject.Properties) {
  $name = $prop.Name; $t = $prop.Value
  $stamp = Join-Path $Stamps "$name.txt"
  $want = "$($t.version) $($t.sha256)"
  $files = $t.files.PSObject.Properties
  $present = -not ($files | Where-Object { -not (Test-Path (Join-Path $Bin $_.Value)) })
  if ($present -and (Test-Path $stamp) -and ((Get-Content $stamp -Raw).Trim() -eq $want)) { Ok "$name $($t.version)"; continue }

  Write-Host "  [descargar] $name $($t.version)" -ForegroundColor Yellow
  $pkg = Join-Path $Dl ("$name-$($t.version)." + $(if ($t.type -eq 'zip') {'zip'} else {'exe'}))
  $part = "$pkg.part"
  $ok = $false
  for ($i = 1; $i -le 3 -and -not $ok; $i++) {
    try {
      Invoke-WebRequest -Uri $t.url -OutFile $part -UseBasicParsing
      $h = (Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash.ToLower()
      if ($h -eq $t.sha256.ToLower()) { Move-Item -Force $part $pkg; $ok = $true }
      else { Remove-Item $part -ErrorAction SilentlyContinue; Warn "SHA256 no coincide (intento $i). Posible descarga corrupta o alterada." }
    } catch { Warn "Descarga fallida (intento $i): $($_.Exception.Message)" }
  }
  if (-not $ok) { Fail "No se pudo obtener $name verificado. No se instala nada no verificado." }

  if ($t.type -eq 'zip') {
    $x = Join-Path $Dl "$name-x"; Remove-Item -Recurse -Force $x -ErrorAction SilentlyContinue
    Expand-Archive -LiteralPath $pkg -DestinationPath $x -Force
    foreach ($f in $files) { Copy-Item -Force (Join-Path $x $f.Name) (Join-Path $Bin $f.Value) }
    Remove-Item -Recurse -Force $x
  } else {
    foreach ($f in $files) { Copy-Item -Force $pkg (Join-Path $Bin $f.Value) }
  }
  Get-ChildItem $Bin | Unblock-File
  Remove-Item $pkg -ErrorAction SilentlyContinue
  Set-Content -Path $stamp -Value $want -Encoding ASCII
  Ok "$name $($t.version) verificado"
}

# Mismo entorno que usa lab.cmd: nada depende del PATH ni de Pythons del sistema.
$env:Path = "$Bin;$env:Path"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Tools 'python'
$env:UV_PYTHON_PREFERENCE = 'only-managed'
$env:UV_PYTHON = $TC.python
$env:UV_CACHE_DIR = Join-Path $StateDir 'uv-cache'
$env:UV_NO_CONFIG = '1'
$env:SOPS_AGE_KEY_FILE = Join-Path $env:APPDATA 'QuantLab\age\keys.txt'
$env:QUANTLAB_ROOT = $Root

# ---------- 4. Python fijo ----------
Step '4/6 Python'
& (Join-Path $Bin 'uv.exe') python install $TC.python
if ($LASTEXITCODE -ne 0) { Fail "No se pudo instalar Python $($TC.python)." }
Ok "Python $($TC.python) (dentro de .tools, aislado del sistema)"

# ---------- 5. Laboratorio ----------
Step '5/6 Laboratorio'
$labArgs = @('setup')
if ($Repair) { $labArgs += '--repair' }
if ($Quiet)  { $labArgs += '--non-interactive' }
& (Join-Path $Root 'lab.cmd') @labArgs
$rc = $LASTEXITCODE

# ---------- 6. Accesos directos ----------
Step '6/6 Accesos directos'
$ws = New-Object -ComObject WScript.Shell
foreach ($d in @([Environment]::GetFolderPath('Desktop'),
                 (Join-Path ([Environment]::GetFolderPath('Programs')) 'QuantLab'))) {
  New-Item -ItemType Directory -Force -Path $d | Out-Null
  $s = $ws.CreateShortcut((Join-Path $d 'QuantLab - Instalar o actualizar.lnk'))
  $s.TargetPath = $RepoSetup; $s.WorkingDirectory = $Root; $s.Save()
  # App de administración (ADR-0014): abre o reutiliza la app; la consola se muestra minimizada.
  $a = $ws.CreateShortcut((Join-Path $d 'QuantLab - Administración.lnk'))
  $a.TargetPath = (Join-Path $Root 'lab.cmd'); $a.Arguments = 'admin'
  $a.WorkingDirectory = $Root; $a.WindowStyle = 7
  $a.Description = 'Estado, manual, disco y memoria, credenciales, terminales, respaldo y modelo de IA'
  $a.Save()
  # Explorador de resultados (ADR-0024)
  $r = $ws.CreateShortcut((Join-Path $d 'QuantLab - Resultados.lnk'))
  $r.TargetPath = (Join-Path $Root 'lab.cmd'); $r.Arguments = 'run resultados --background'
  $r.WorkingDirectory = $Root; $r.WindowStyle = 7
  $r.Description = 'Corridas, comparaciones, autorizaciones de out-of-sample y hold-out, y datos descargados'
  $r.Save()
}
Ok 'Escritorio y menú Inicio (instalar o actualizar · administración · resultados)'

if ($rc -eq 0) { Write-Host "`nQuantLab listo en $Root" -ForegroundColor Green }
else { Write-Host "`nQuantLab instalado con pendientes (ver arriba). Registro: $LogFile" -ForegroundColor Yellow }
Stop-Transcript | Out-Null
exit $rc
