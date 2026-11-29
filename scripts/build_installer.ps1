param([Parameter(Mandatory=$true)][string]$Version)
$ErrorActionPreference = 'Stop'
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid version' }
Set-Location (Join-Path $PSScriptRoot '..')
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($compiler) { $iscc = $compiler.Source } else { $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (!(Test-Path $iscc)) { throw 'Inno Setup 6 compiler not found' }
& $iscc "/DAppVersion=$Version" 'scripts\vicehex.iss'
if ($LASTEXITCODE -ne 0) { throw 'Installer compilation failed' }
$path = "build_out\artifacts\ViceHex-$Version-windows-x64-setup.exe"
$hash = (Get-FileHash $path -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -Encoding ascii -Path "$path.sha256" -Value "$hash  $(Split-Path $path -Leaf)"
