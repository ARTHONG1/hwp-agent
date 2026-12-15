@echo off
setlocal DisableDelayedExpansion
set "DEST=%USERPROFILE%\HWP-Workspace"
echo HWP Agent for Windows x64
echo Target: "%DEST%"
echo Downloads local runtimes and checks sample documents.
echo Existing workspaces will not be overwritten.
choice /c YN /n /m "Install now? [Y/N] "
if errorlevel 2 exit /b 2
if not errorlevel 1 exit /b 2
call "%~dp0setup-hwp-workspace\setup.cmd" "%DEST%"
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" (
 echo Ready. Check the Hancom status above.
 echo Open "%DEST%" in your editor.
) else (
 echo Setup did not complete. Review the message above.
)
pause
exit /b %RC%
