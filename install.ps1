# Installs or updates Recollie on Windows 10 and 11. Needs neither Python nor Node nor administrator rights.
#
#   irm https://github.com/alakyahya/recollie/releases/latest/download/install.ps1 | iex
#
# Inside an unpacked download or a git checkout it installs right there; otherwise it downloads the newest release into %USERPROFILE%\Recollie.
# Running it again updates the program. data\, backups\ and .venv\ are never replaced. Everything it downloads stays inside the folder.
# This file is plain ASCII on purpose: Windows PowerShell reads anything else wrong when it comes from the web.
param(
    [string]$Dir,                         # where to install
    [string]$Zip,                         # a recollie.zip on this computer, instead of the download
    [switch]$Yes,                         # ask nothing
    [switch]$FilesOnly,                   # bring the program and its packages, and leave the questions to setup.py; AGENT-INSTALL.md does it like this
    # The answers; scripts\setup.py explains them.
    [string]$Language, [string]$Name, [ValidateSet('', 'yes', 'no')][string]$Meaning = '', [string]$Agents, [string]$Ai, [string]$Folders,
    [ValidateSet('', 'yes', 'no')][string]$Autostart = '',
    [int]$Port,
    [switch]$NoStart
)

function Install-Recollie {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads many times slower
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $release = 'https://github.com/alakyahya/recollie/releases/latest/download/recollie.zip'
    $uvZip = 'https://github.com/astral-sh/uv/releases/download/0.11.24/uv-x86_64-pc-windows-msvc.zip'
    $uvHash = 'af9573a2e36f7020b18ec5fdde20117aae74bbad3f4acb3dc3fc03319f1aa083'

    if ([Environment]::OSVersion.Version.Major -lt 10 -or -not [Environment]::Is64BitOperatingSystem) { throw 'Recollie needs 64-bit Windows 10 or 11.' }
    function Invoke-Checked([string]$What, [string]$Program, [string[]]$Arguments) {
        & $Program @Arguments
        if ($LASTEXITCODE -ne 0) { throw "$What failed (exit code $LASTEXITCODE). Nothing of your data was changed; the message above says why." }
    }

    # 1. The program
    $here = $PSScriptRoot -and (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'backend\server.py'))
    if ($here -and -not $Dir -and -not $Zip) { $root = $PSScriptRoot }
    else {
        $root = if ($Dir) { $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Dir) } else { Join-Path $env:USERPROFILE 'Recollie' }
        if (Test-Path -LiteralPath (Join-Path $root '.git')) { throw "$root is a git checkout. Update it with git pull, then run install.bat in it." }
        $known = Test-Path -LiteralPath (Join-Path $root 'backend\server.py')
        if (-not $known -and (Test-Path -LiteralPath $root) -and (Get-ChildItem -LiteralPath $root -Force | Select-Object -First 1)) { throw "$root already has other files in it. Choose another folder with -Dir." }
        $new = Join-Path $root 'runtime\new'
        if (Test-Path -LiteralPath $new) { Remove-Item -LiteralPath $new -Recurse -Force }
        New-Item -ItemType Directory -Force $new | Out-Null
        if ($Zip) { $file = (Resolve-Path -LiteralPath $Zip).ProviderPath }
        else {
            Write-Host 'Downloading Recollie...'
            $file = Join-Path $new 'recollie.zip'
            Invoke-WebRequest -UseBasicParsing -Uri $release -OutFile $file
            Invoke-WebRequest -UseBasicParsing -Uri "$release.sha256" -OutFile "$file.sha256"
            $wanted = ((Get-Content -LiteralPath "$file.sha256" -Raw) -split '\s+')[0]
            if ($wanted -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $wanted) { throw 'The download of Recollie is damaged. Try again.' }
        }
        Expand-Archive -LiteralPath $file -DestinationPath $new -Force
        $fresh = Join-Path $new 'Recollie'
        if (-not (Test-Path -LiteralPath (Join-Path $fresh 'backend\server.py')) -or -not (Test-Path -LiteralPath (Join-Path $fresh 'dist\index.html'))) { throw 'The download is not a Recollie release.' }
        $python = Join-Path $root '.venv\Scripts\python.exe'
        if ($known -and (Test-Path -LiteralPath $python)) { Invoke-Checked 'Stopping the running service' $python @((Join-Path $root 'scripts\launch.py'), '--stop') }
        # The version from before goes into backups\, and comes back if something is in the way.
        $before = Join-Path $root ('backups\program-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        $moved = @()
        try {
            foreach ($item in Get-ChildItem -LiteralPath $fresh -Force) {
                if ($item.Name -in 'data', 'backups', 'runtime', '.venv') { continue }
                $target = Join-Path $root $item.Name
                if (Test-Path -LiteralPath $target) {
                    New-Item -ItemType Directory -Force $before | Out-Null
                    Move-Item -LiteralPath $target -Destination $before
                    $moved += $item.Name
                }
                Move-Item -LiteralPath $item.FullName -Destination $root
            }
        }
        catch {
            foreach ($name in $moved) {
                $target = Join-Path $root $name
                if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
                Move-Item -LiteralPath (Join-Path $before $name) -Destination $root
            }
            throw
        }
        Remove-Item -LiteralPath $new -Recurse -Force
    }
    Write-Host "Folder: $root"
    $runtime = Join-Path $root 'runtime'
    New-Item -ItemType Directory -Force $runtime | Out-Null

    # 2. Python and the packages, by uv. Both stay inside the folder and change nothing else on the computer.
    $uv = Join-Path $runtime 'uv\uv.exe'
    if (-not (Test-Path -LiteralPath $uv)) {
        Write-Host 'Downloading uv, which brings Python along...'
        $file = Join-Path $runtime 'uv.zip'
        Invoke-WebRequest -UseBasicParsing -Uri $uvZip -OutFile $file
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $uvHash) { Remove-Item -LiteralPath $file; throw 'The download of uv is damaged. Try again.' }
        Expand-Archive -LiteralPath $file -DestinationPath (Join-Path $runtime 'uv') -Force
        Remove-Item -LiteralPath $file
    }
    $settings = @{ UV_PYTHON_INSTALL_DIR = "$runtime\python"; UV_CACHE_DIR = "$runtime\cache"; UV_PYTHON_PREFERENCE = 'only-managed'; UV_NO_CONFIG = '1'; UV_PYTHON_INSTALL_BIN = '0'; UV_PYTHON_INSTALL_REGISTRY = '0'; VIRTUAL_ENV = $null }
    $kept = @{}
    foreach ($key in $settings.Keys) { $kept[$key] = [Environment]::GetEnvironmentVariable($key); [Environment]::SetEnvironmentVariable($key, $settings[$key]) }
    $python = Join-Path $root '.venv\Scripts\python.exe'
    Push-Location -LiteralPath $root
    try {
        $works = $false
        if (Test-Path -LiteralPath $python) { & $python -c 'import sys; sys.exit(sys.version_info < (3, 11))'; $works = $LASTEXITCODE -eq 0 }
        if (-not $works) {
            Write-Host 'Preparing Python...'
            Invoke-Checked 'Preparing Python' $uv @('venv', '--quiet', '--clear', '--python', 'cpython-3.11-windows-x86_64-none', '.venv')
        }
        Write-Host 'Installing packages...'
        Invoke-Checked 'Installing the packages' $uv @('pip', 'install', '--quiet', '--python', $python, '-r', 'requirements.lock.txt', '-r', 'requirements-media.txt')
        if (Test-Path -LiteralPath "$runtime\cache") { Remove-Item -LiteralPath "$runtime\cache" -Recurse -Force -ErrorAction SilentlyContinue }

        # 3. The interface. A release has it ready; a git checkout builds it.
        if (-not (Test-Path -LiteralPath 'dist\index.html') -or (Test-Path -LiteralPath '.git')) {
            if (-not (Get-Command npx.cmd -ErrorAction SilentlyContinue)) { throw 'A git checkout has no ready interface. Install Node.js 20 or newer, or use recollie.zip from the releases page.' }
            Write-Host 'Building the interface...'
            Invoke-Checked 'Installing the interface packages' 'npx.cmd' @('--yes', 'pnpm@11', 'install', '--frozen-lockfile')
            Invoke-Checked 'Building the interface' 'npx.cmd' @('--yes', 'pnpm@11', 'build')
        }

        # 4. Questions, agents, start
        if ($FilesOnly) { Write-Host 'The program is ready. Next: .\.venv\Scripts\python.exe scripts\setup.py --who'; return }
        $answers = @('scripts\setup.py')
        if ($Yes) { $answers += '--yes' }
        if ($NoStart) { $answers += '--no-start' }
        foreach ($pair in @('language', $Language), @('name', $Name), @('agents', $Agents), @('ai', $Ai), @('meaning', $Meaning), @('folders', $Folders), @('autostart', $Autostart)) {
            if ($pair[1]) { $answers += "--$($pair[0])=$($pair[1])" }
        }
        if ($Port) { $answers += "--port=$Port" }
        Invoke-Checked 'The setup' $python $answers
    }
    finally {
        Pop-Location
        foreach ($key in $kept.Keys) { [Environment]::SetEnvironmentVariable($key, $kept[$key]) }
    }
}

try { Install-Recollie }
catch {
    Write-Host "`nRecollie was not installed: $($_.Exception.Message)" -ForegroundColor Red
    if ($PSCommandPath) { exit 1 }   # from the web there is no file, and exit would close the window of the person
}
