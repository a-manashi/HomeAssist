# Standard Phase 1 verification workflow (Windows PowerShell).
# Uses Mode B host connection settings against Docker-published ports.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$failed = $false

function Invoke-Step([string]$Name, [scriptblock]$Block) {
  Write-Host "==> $Name"
  try {
    & $Block
    if ($null -ne $LASTEXITCODE -and $LASTEXITCODE -ne 0) {
      throw "Step failed with exit code $LASTEXITCODE"
    }
  } catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    $script:failed = $true
  }
}

function Test-Python312Compatible([string]$PythonExe) {
  if (-not (Test-Path -LiteralPath $PythonExe) -and $PythonExe -notmatch '^(py|python)(\.exe)?$') {
    # Allow bare launcher/command names that resolve via PATH.
    $command = Get-Command $PythonExe -ErrorAction SilentlyContinue
    if (-not $command) {
      return $false
    }
  }

  $versionOutput = & $PythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')" 2>$null
  if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($versionOutput)) {
    return $false
  }

  try {
    $version = [version](($versionOutput | Select-Object -First 1).ToString().Trim())
  } catch {
    return $false
  }

  return ($version.Major -eq 3 -and $version.Minor -eq 12)
}

function Resolve-HomeAssistPython {
  $candidates = @(
    (Join-Path $Root 'backend\.venv\Scripts\python.exe'),
    (Join-Path $Root 'backend\.venv\bin\python'),
    'py -3.12',
    'python'
  )

  foreach ($candidate in $candidates) {
    if ($candidate -eq 'py -3.12') {
      $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
      if (-not $pyLauncher) {
        continue
      }
      $versionOutput = & py -3.12 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')" 2>$null
      if ($LASTEXITCODE -eq 0 -and $versionOutput) {
        try {
          $version = [version](($versionOutput | Select-Object -First 1).ToString().Trim())
          if ($version.Major -eq 3 -and $version.Minor -eq 12) {
            return @{ Exe = 'py'; Args = @('-3.12') }
          }
        } catch {
          continue
        }
      }
      continue
    }

    if ($candidate -eq 'python') {
      $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
      if (-not $pythonCmd) {
        continue
      }
      if (Test-Python312Compatible 'python') {
        return @{ Exe = 'python'; Args = @() }
      }
      continue
    }

    if (Test-Path -LiteralPath $candidate) {
      if (Test-Python312Compatible $candidate) {
        return @{ Exe = $candidate; Args = @() }
      }
    }
  }

  throw @"
No compatible Python 3.12 interpreter found.

Install Python 3.12 and either:
  1) Create the backend virtualenv:  cd backend; py -3.12 -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt
  2) Or ensure `py -3.12` / `python` resolves to Python 3.12 on PATH.
"@
}

# Load credentials from .env without using Docker DNS hosts for host-side tests.
if (Test-Path .env) {
  Get-Content .env | ForEach-Object {
    if ($_ -match '^\s*#' -or $_ -match '^\s*$') { return }
    $pair = $_.Split('=', 2)
    if ($pair.Length -eq 2) {
      $name = $pair[0].Trim()
      $value = $pair[1].Trim()
      if ($name -notin @(
          'MYSQL_HOST', 'MYSQL_PORT', 'REDIS_HOST', 'REDIS_PORT',
          'CELERY_BROKER_URL', 'CELERY_RESULT_BACKEND'
        )) {
        Set-Item -Path "Env:$name" -Value $value
      }
    }
  }
}

$env:MYSQL_HOST = if ($env:MYSQL_HOST_OVERRIDE) { $env:MYSQL_HOST_OVERRIDE } else { '127.0.0.1' }
$env:MYSQL_PORT = if ($env:MYSQL_PORT_OVERRIDE) { $env:MYSQL_PORT_OVERRIDE } else { '3307' }
$env:REDIS_HOST = if ($env:REDIS_HOST_OVERRIDE) { $env:REDIS_HOST_OVERRIDE } else { '127.0.0.1' }
$env:REDIS_PORT = if ($env:REDIS_PORT_OVERRIDE) { $env:REDIS_PORT_OVERRIDE } else { '6379' }
$env:CELERY_BROKER_URL = if ($env:CELERY_BROKER_URL_OVERRIDE) { $env:CELERY_BROKER_URL_OVERRIDE } else { 'redis://127.0.0.1:6379/1' }
$env:CELERY_RESULT_BACKEND = if ($env:CELERY_RESULT_BACKEND_OVERRIDE) { $env:CELERY_RESULT_BACKEND_OVERRIDE } else { 'redis://127.0.0.1:6379/2' }

$python = Resolve-HomeAssistPython
Write-Host "Using Python: $($python.Exe) $($python.Args -join ' ')"

function Invoke-BackendPython([string[]]$ModuleArgs) {
  Push-Location (Join-Path $Root 'backend')
  try {
    & $python.Exe @($python.Args + @('-m') + $ModuleArgs)
    if ($null -ne $LASTEXITCODE -and $LASTEXITCODE -ne 0) {
      throw "Python command failed with exit code $LASTEXITCODE"
    }
  } finally {
    Pop-Location
  }
}

Invoke-Step 'Frontend lint' { npm run lint }
Invoke-Step 'Frontend typecheck' { npm run typecheck }
Invoke-Step 'Frontend production builds' { npm run build }
Invoke-Step 'Backend lint (ruff)' { Invoke-BackendPython @('ruff', 'check', 'app', 'tests') }
Invoke-Step 'Backend typecheck (mypy)' { Invoke-BackendPython @('mypy', 'app') }
Invoke-Step 'Backend pytest' { Invoke-BackendPython @('pytest', '-v') }

if ($failed) {
  Write-Host 'Tests failed.' -ForegroundColor Red
  exit 1
}

Write-Host 'All checks passed.' -ForegroundColor Green
