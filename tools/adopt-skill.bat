@echo off
rem Adopt skills that exist in the skill dir but not in repo\skills.
rem Copy into repo, then replace the local folder with a junction.
setlocal
set "BASE=%USERPROFILE%\skill-sync"
set "LOG=%BASE%\sync.log"

if not exist "%BASE%\.git" exit /b 0
set "SKILLDIR="
if exist "%BASE%\skilldir.txt" set /p SKILLDIR=<"%BASE%\skilldir.txt"
if "%SKILLDIR%"=="" set "SKILLDIR=%USERPROFILE%\.doubao\agent_mode\workspace\.user_skills"
if not exist "%SKILLDIR%" exit /b 0

for /d %%S in ("%SKILLDIR%\*") do (
  if not exist "%BASE%\skills\%%~nxS" (
    if exist "%SKILLDIR%\%%~nxS\SKILL.md" (
      dir /AL /B "%SKILLDIR%" 2>nul | find /I "%%~nxS" >nul
      if errorlevel 1 (
        echo [adopt] %%~nxS >>"%LOG%"
        robocopy "%SKILLDIR%\%%~nxS" "%BASE%\skills\%%~nxS" /E /R:1 /W:1 /NJH /NJS /NDL /NP >>"%LOG%" 2>&1
        if not errorlevel 8 (
          rmdir /S /Q "%SKILLDIR%\%%~nxS"
          mklink /J "%SKILLDIR%\%%~nxS" "%BASE%\skills\%%~nxS" >>"%LOG%" 2>&1
        )
      )
    )
  )
)
exit /b 0
