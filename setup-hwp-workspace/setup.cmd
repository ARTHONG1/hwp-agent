@echo off
setlocal DisableDelayedExpansion
if "%~1"=="" (
 echo Usage: setup.cmd "C:\Path\To\NewWorkspace"
 exit /b 2
)
set "HWP_DEST=%~f1"
set "HWP_BOOT=%~dp0scripts\install.py"
set "HWP_PY_URL=https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg"
set "HWP_PY_HASH=0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8"
set "HWP_TMP=%TEMP%\hwpkit-%RANDOM%-%RANDOM%-%RANDOM%"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64'){throw 'Windows x64 is required'}; $p=$env:HWP_DEST; if((Test-Path -LiteralPath $p) -and ((-not (Test-Path -LiteralPath $p -PathType Container)) -or (Get-ChildItem -Force -LiteralPath $p | Select-Object -First 1))){throw 'Select a new or empty directory. For an existing installation use tools\check.cmd'}; if($p.Length -gt 92){throw 'Please select a shorter workspace path'}; $d=New-Item -ItemType Directory -Path $env:HWP_TMP; $z=Join-Path $d 'runtime.zip'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Write-Host 'Preparing project Python 3.12.10...'; (New-Object Net.WebClient).DownloadFile($env:HWP_PY_URL,$z); if([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($z))).Replace('-','') -ne $env:HWP_PY_HASH){throw 'Python archive checksum mismatch'}; Add-Type -AssemblyName System.IO.Compression.FileSystem; [IO.Compression.ZipFile]::ExtractToDirectory($z,$d.FullName)"
if errorlevel 1 exit /b 1
"%HWP_TMP%\tools\python.exe" -I -B -X utf8 "%HWP_BOOT%" "%HWP_DEST%"
set "HWP_STATUS=%ERRORLEVEL%"
powershell.exe -NoProfile -NonInteractive -Command "$t=[IO.Path]::GetFullPath($env:TEMP).TrimEnd('\');$d=Get-Item -LiteralPath $env:HWP_TMP -ErrorAction Stop; if($d.Parent.FullName -eq $t -and $d.Name -match '^hwpkit-\d+-\d+-\d+$' -and -not ($d.Attributes -band [IO.FileAttributes]::ReparsePoint)){Remove-Item -LiteralPath $d.FullName -Recurse -Force}"
exit /b %HWP_STATUS%
