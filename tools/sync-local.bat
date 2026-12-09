@echo off
rem Local sync: pull repo, adopt new local skills, relink junctions, commit+push.
rem Run every 30 min by Task Scheduler. Logs to sync.log.
setlocal
set "BASE=%USERPROFILE%\skill-sync"
set "LOG=%BASE%\sync.log"

if not exist "%BASE%\.git" exit /b 0
where git >nul 2>nul
if errorlevel 1 exit /b 0

set "SKILLDIR="
if exist "%BASE%\skilldir.txt" set /p SKILLDIR=<"%BASE%\skilldir.txt"
if "%SKILLDIR%"=="" set "SKILLDIR=%USERPROFILE%\.doubao\agent_mode\workspace\.user_skills"
if not exist "%SKILLDIR%" exit /b 0

echo ==== %DATE% %TIME% ==== >>"%LOG%"
if exist "%BASE%\.git\rebase-apply" git -C "%BASE%" rebase --abort >>"%LOG%" 2>&1
git -C "%BASE%" pull --rebase --autostash >>"%LOG%" 2>&1

rem 1) adopt skills that exist locally but not in the repo
call "%BASE%\tools\adopt-skill.bat"

rem 2) relink: every repo skill must be a junction in the skill dir
for /d %%S in ("%BASE%\skills\*") do (
  if exist "%SKILLDIR%\%%~nxS" (
    dir /AL "%SKILLDIR%" 2>nul | find /I "%%~nxS" >nul
    if errorlevel 1 echo [WARN] %%~nxS is a real folder, delete it and rerun >>"%LOG%"
  ) else (
    mklink /J "%SKILLDIR%\%%~nxS" "%%~fS" >>"%LOG%" 2>&1
  )
)

rem 3) commit and push
git -C "%BASE%" add -A
git -C "%BASE%" diff --cached --quiet
if errorlevel 1 (
  git -C "%BASE%" commit -m "auto sync" >>"%LOG%" 2>&1
  git -C "%BASE%" push >>"%LOG%" 2>&1
)
exit /b 0
