#Requires -Version 5.1
<#
.SYNOPSIS
Checks the BLDC app, optionally publishes source to GitHub, then opens Streamlit.
.EXAMPLE
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\DEPLOY_GITHUB_STREAMLIT.ps1
.EXAMPLE
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\DEPLOY_GITHUB_STREAMLIT.ps1 -Publish -InstallTools -InstallDependencies -Visibility public
.NOTES
Default: local checks only. -Publish creates/updates GitHub source; Streamlit
app creation and account authorization are completed in its browser form.
#>
[CmdletBinding()]
param(
    [string]$ProjectPath = '',
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$')]
    [string]$RepoName = 'bldc-analytics-lab',
    [ValidateSet('private', 'public')][string]$Visibility = 'private',
    [string]$GitName = '',
    [string]$GitEmail = '',
    [switch]$Publish,
    [switch]$InstallTools,
    [switch]$InstallDependencies,
    [switch]$SkipTests,
    [switch]$NoBrowser
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# Native nonzero exit codes are checked explicitly, also on Windows PowerShell 5.
if (Test-Path variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}

function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed (exit $LASTEXITCODE): $([IO.Path]::GetFileName($Executable)). Read its output above."
    }
}

function Invoke-Probe {
    param([string]$Executable, [string[]]$Arguments)
    # Expected nonzero exits must not become NativeCommandError on PS 5.1.
    $ErrorActionPreference = 'Continue'
    $captured = @(& $Executable @Arguments 2>$null)
    return [pscustomobject]@{ Code = $LASTEXITCODE; Output = $captured }
}

function Refresh-ToolPath {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machine;$userPath;$env:Path"
}

function Find-Application {
    param([string]$Name)
    $found = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { return $found.Source }
    $candidates = @()
    if ($Name -eq 'git') {
        $candidates = @("$env:ProgramFiles\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe")
    } elseif ($Name -eq 'gh') {
        $candidates = @("$env:ProgramFiles\GitHub CLI\gh.exe", "$env:LOCALAPPDATA\Programs\GitHub CLI\gh.exe")
    }
    foreach ($candidate in $candidates) { if (Test-Path -LiteralPath $candidate) { return $candidate } }
    return $null
}

function Install-WinGetPackage {
    param([string]$PackageId)
    if (!$InstallTools) { throw "$PackageId belum tersedia. Jalankan kembali dengan -InstallTools atau pasang alat tersebut." }
    $manager = Find-Application 'winget'
    if (!$manager) { throw 'winget tidak tersedia. Pasang App Installer dari Microsoft Store, lalu jalankan lagi.' }
    Write-Host "Memasang $PackageId ..."
    Invoke-Checked $manager @('install', '--id', $PackageId, '--exact', '--source', 'winget', '--accept-source-agreements', '--accept-package-agreements') | Out-Host
    Refresh-ToolPath
}

function Ensure-Application {
    param([string]$Name, [string]$PackageId)
    $found = Find-Application $Name
    if ($found) { return $found }
    Install-WinGetPackage $PackageId
    $found = Find-Application $Name
    if (!$found) { throw "$Name belum terdeteksi. Tutup dan buka ulang PowerShell, lalu jalankan perintah yang sama." }
    return $found
}

if (!$ProjectPath) { $ProjectPath = Split-Path -Parent $PSScriptRoot }
$project = (Resolve-Path -LiteralPath $ProjectPath).Path.TrimEnd('\', '/')
if (!(Test-Path -LiteralPath (Join-Path $project 'app.py'))) { throw 'Pilih root proyek yang berisi app.py.' }
$python = Join-Path $project '.venv\Scripts\python.exe'
$originalMode = [Environment]::GetEnvironmentVariable('BLDC_MODE', 'Process')
$originalHardware = [Environment]::GetEnvironmentVariable('BLDC_ENABLE_HARDWARE', 'Process')
$originalSitl = [Environment]::GetEnvironmentVariable('BLDC_SITL_QUALIFIED', 'Process')
$gitListFile = $null
Push-Location -LiteralPath $project
try {
    $env:BLDC_MODE = 'cloud'
    $env:BLDC_ENABLE_HARDWARE = '0'
    $env:BLDC_SITL_QUALIFIED = '0'
    if (!(Test-Path -LiteralPath $python)) {
        if (!$InstallDependencies) { throw '.venv belum ada. Jalankan kembali dengan -InstallDependencies.' }
        $launcher = Find-Application 'py'
        if (!$launcher) {
            $null = Ensure-Application 'py' 'Python.Python.3.13'
            $launcher = Find-Application 'py'
        }
        $pythonVersion = Invoke-Probe $launcher @('-3.13', '--version')
        if ($pythonVersion.Code -ne 0) {
            Install-WinGetPackage 'Python.Python.3.13'
            $launcher = Find-Application 'py'
            if (!$launcher) { throw 'Python launcher belum terdeteksi setelah instalasi. Buka terminal baru dan ulangi.' }
            $pythonVersion = Invoke-Probe $launcher @('-3.13', '--version')
            if ($pythonVersion.Code -ne 0) { throw 'Python 3.13 belum tersedia melalui py. Periksa instalasi Python lalu ulangi.' }
        }
        Invoke-Checked $launcher @('-3.13', '-m', 'venv', '.venv') | Out-Host
    }
    if ($InstallDependencies) {
        Invoke-Checked $python @('-m', 'pip', 'install', '-r', 'requirements.txt') | Out-Host
    }
    Write-Host 'Memeriksa dependency dan paket aplikasi ...'
    Invoke-Checked $python @('-m', 'pip', 'check') | Out-Host
    Invoke-Checked $python @('-B', 'scripts/deploy_preflight.py') | Out-Host
    if (!$SkipTests) {
        $testTemp = [IO.Path]::GetFullPath((Join-Path $project '.pytest-tmp'))
        if (!$testTemp.StartsWith($project + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Direktori sementara tes di luar proyek.' }
        Invoke-Checked $python @('-B', '-m', 'pytest', '-q', '--tb=short', '--basetemp', $testTemp) | Out-Host
    } else { Write-Host 'Tes dilewati karena -SkipTests dipilih.' }
    if (!$Publish) {
        Write-Host 'Pemeriksaan lokal selesai. Tidak ada login, commit, repository baru, atau push.'
        Write-Host 'Untuk unggah: jalankan lagi dengan -Publish -InstallTools -Visibility public.'
        return
    }

    $git = Ensure-Application 'git' 'Git.Git'
    $gh = Ensure-Application 'gh' 'GitHub.cli'
    # Refuse accidental use of a parent repository, including the old practicum.
    $existingTop = Invoke-Probe $git @('rev-parse', '--show-toplevel')
    if ($existingTop.Code -eq 0) {
        $top = [IO.Path]::GetFullPath(($existingTop.Output -join '').Trim()).TrimEnd('\', '/')
        if (![String]::Equals($top, $project, [StringComparison]::OrdinalIgnoreCase)) { throw 'Folder ini berada dalam repository lain. Gunakan checkout mandiri.' }
        $branch = ((Invoke-Checked $git @('branch', '--show-current')) -join '').Trim()
        if ($branch -ne 'main') { throw "Branch aktif '$branch'. Skrip tidak mengganti branch lama otomatis; gunakan branch main yang sudah Anda siapkan." }
    } elseif (Test-Path -LiteralPath '.git') {
        throw 'Metadata Git ada tetapi repository tidak dapat dibaca. Perbaiki sebelum melanjutkan.'
    } else {
        Invoke-Checked $git @('init', '--initial-branch=main') | Out-Host
    }

    # Validate tracked files, including files that .gitignore cannot protect.
    $tracked = @(Invoke-Checked $git @('-c', 'core.quotepath=false', 'ls-files'))
    $gitListFile = [IO.Path]::GetTempFileName()
    ConvertTo-Json -InputObject $tracked -Compress | Set-Content -LiteralPath $gitListFile -Encoding UTF8
    Invoke-Checked $python @('-B', 'scripts/deploy_preflight.py', '--validate-paths-json', $gitListFile) | Out-Host
    $files = @((Invoke-Checked $python @('-B', 'scripts/deploy_preflight.py', '--files-json')) | ConvertFrom-Json)
    if (!$files.Count) { throw 'Tidak ada source yang dapat diunggah.' }

    $authentication = Invoke-Probe $gh @('auth', 'status', '--hostname', 'github.com')
    if ($authentication.Code -ne 0) {
        Write-Host 'Selesaikan login GitHub pada browser. Jangan menempelkan token ke source.'
        Invoke-Checked $gh @('auth', 'login', '--hostname', 'github.com', '--git-protocol', 'https', '--web', '--scopes', 'workflow') | Out-Host
    }
    Invoke-Checked $gh @('auth', 'setup-git', '--hostname', 'github.com') | Out-Host
    $githubProfile = (Invoke-Checked $gh @('api', 'user')) | ConvertFrom-Json
    $owner = [string]$githubProfile.login
    $repository = "$owner/$RepoName"
    $remote = "https://github.com/$repository.git"
    $remotes = @(Invoke-Checked $git @('remote'))
    if ($remotes -contains 'origin') {
        $origin = ((Invoke-Checked $git @('remote', 'get-url', 'origin')) -join '').Trim()
        if ($origin -ne $remote -and $origin -ne $remote.Substring(0, $remote.Length - 4) -and $origin -ne "git@github.com:$repository.git") {
            throw 'origin tidak sesuai akun/nama repository yang dipilih. Skrip mempertahankan remote lama; periksa git remote -v.'
        }
        $repoInfo = (Invoke-Checked $gh @('repo', 'view', $repository, '--json', 'nameWithOwner,isEmpty,visibility')) | ConvertFrom-Json
    } else {
        # A successful account repository listing distinguishes absence from login/network failure.
        $query = '/user/repos?affiliation=owner&per_page=100'
        $owned = @((Invoke-Checked $gh @('api', '--paginate', $query, '--jq', '.[].full_name')))
        if ($owned -contains $repository) {
            $repoInfo = (Invoke-Checked $gh @('repo', 'view', $repository, '--json', 'nameWithOwner,isEmpty,visibility')) | ConvertFrom-Json
            if (!$repoInfo.isEmpty) { throw 'Repository tujuan sudah berisi commit dan belum menjadi origin proyek ini. Pilih nama repository baru atau hubungkan checkout yang benar.' }
        } else {
            Invoke-Checked $gh @('repo', 'create', $repository, "--$Visibility", '--description', 'PrototypePerformance - BLDC Analytics Lab') | Out-Host
            $repoInfo = (Invoke-Checked $gh @('repo', 'view', $repository, '--json', 'nameWithOwner,isEmpty,visibility')) | ConvertFrom-Json
        }
        Invoke-Checked $git @('remote', 'add', 'origin', $remote) | Out-Host
    }

    # Local identity only; existing identity is preserved unless explicitly supplied.
    $existingName = (Invoke-Probe $git @('config', 'user.name')).Output
    $existingEmail = (Invoke-Probe $git @('config', 'user.email')).Output
    if ($GitName) { Invoke-Checked $git @('config', '--local', 'user.name', $GitName) | Out-Host }
    elseif (!$existingName) { Invoke-Checked $git @('config', '--local', 'user.name', $owner) | Out-Host }
    if ($GitEmail) { Invoke-Checked $git @('config', '--local', 'user.email', $GitEmail) | Out-Host }
    elseif (!$existingEmail) { Invoke-Checked $git @('config', '--local', 'user.email', "$($githubProfile.id)+$owner@users.noreply.github.com") | Out-Host }

    Write-Host "Menyiapkan $($files.Count) source/demo files untuk $repository ($($repoInfo.visibility))."
    foreach ($relative in $files) { Invoke-Checked $git @('add', '--', $relative) | Out-Host }
    # Record deletion only for already approved tracked source paths.
    Invoke-Checked $git @('add', '--update') | Out-Host
    $tracked = @(Invoke-Checked $git @('-c', 'core.quotepath=false', 'ls-files'))
    ConvertTo-Json -InputObject $tracked -Compress | Set-Content -LiteralPath $gitListFile -Encoding UTF8
    Invoke-Checked $python @('-B', 'scripts/deploy_preflight.py', '--validate-paths-json', $gitListFile) | Out-Host
    & $git diff --cached --quiet
    $difference = $LASTEXITCODE
    if ($difference -eq 1) { Invoke-Checked $git @('commit', '-m', 'Prepare BLDC dashboard for Streamlit deployment') | Out-Host }
    elseif ($difference -ne 0) { throw 'Tidak dapat memeriksa staged changes.' }
    else { Write-Host 'Tidak ada perubahan baru; commit dilewati.' }
    Invoke-Checked $git @('push', '--set-upstream', 'origin', 'main') | Out-Host

    Write-Host ''
    Write-Host "Source sudah di GitHub: https://github.com/$repository"
    Write-Host 'Lanjutkan di https://share.streamlit.io/: Create app > Yup, I have an app.'
    Write-Host "Repository: $repository | Branch: main | Main file path: app.py"
    Write-Host 'Advanced settings: pilih Python 3.13. Secrets kosong untuk demo/CSV.'
    Write-Host 'Klik Deploy, tunggu build, lalu gunakan URL .streamlit.app yang benar-benar diberikan.'
    Write-Host 'Periksa akses publik, Coba Demo Lengkap, tema, tujuh menu, serta PDF/CSV.'
    Write-Host 'Push GitHub selesai; status hosting belum diverifikasi oleh skrip ini.'
    if (!$NoBrowser) { Start-Process 'https://share.streamlit.io/' }
} finally {
    if ($gitListFile -and (Test-Path -LiteralPath $gitListFile)) { Remove-Item -LiteralPath $gitListFile }
    [Environment]::SetEnvironmentVariable('BLDC_MODE', $originalMode, 'Process')
    [Environment]::SetEnvironmentVariable('BLDC_ENABLE_HARDWARE', $originalHardware, 'Process')
    [Environment]::SetEnvironmentVariable('BLDC_SITL_QUALIFIED', $originalSitl, 'Process')
    Pop-Location
}
