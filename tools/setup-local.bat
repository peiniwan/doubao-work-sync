@echo off
rem One-time local setup: clone repo, remember skill dir, link every skill as a junction.
rem usage: tools\setup-local.bat <repo-url> ["<skill-dir>"]
setlocal
set "BASE=%USERPROFILE%\skill-sync"
set "REPOURL=%~1"
set "SKILLDIR=%~2"

echo ================================================
echo   dual-sync  /  local setup
echo ================================================
echo.

where git >nul 2>nul
if errorlevel 1 (
  echo [!] git not found. Install Git for Windows first.
  exit /b 1
)

if not exist "%BASE%\.git" (
  if "%REPOURL%"=="" (
    echo [!] repo url required on first run:
    echo     tools\setup-local.bat https://github.com/you/your-repo.git "C:\path\to\skills"
    exit /b 1
  )
  git clone "%REPOURL%" "%BASE%"
  if errorlevel 1 exit /b 1
) else (
  git -C "%BASE%" pull --rebase --autostash
)

if "%SKILLDIR%"=="" (
  echo [!] skill dir not given, using default:
  echo     %%USERPROFILE%%\.doubao\agent_mode\workspace\.user_skills
  set "SKILLDIR=%USERPROFILE%\.doubao\agent_mode\workspace\.user_skills"
)
> "%BASE%\skilldir.txt" echo %SKILLDIR%
if not exist "%SKILLDIR%" mkdir "%SKILLDIR%"

set "N=0"
for /d %%S in ("%BASE%\skills\*") do set /a N+=1 >nul
if "%N%"=="0" (
  echo [!] No skills in "%BASE%\skills".
  echo     Add a folder containing SKILL.md, commit and push, then re-run.
  exit /b 1
)
echo [i] %N% skill(s) found in repo.

for /d %%S in ("%BASE%\skills\*") do (
  if exist "%SKILLDIR%\%%~nxS" (
    dir /AL "%SKILLDIR%" 2>nul | find /I "%%~nxS" >nul
    if errorlevel 1 echo [WARN] %%~nxS exists as a real folder, skipped
  ) else (
    mklink /J "%SKILLDIR%\%%~nxS" "%%~fS" >nul
    echo [link] %%~nxS
  )
)

echo.
echo Done. Register the 30-minute task:
echo   schtasks /create /tn SkillSync /tr "%BASE%\tools\sync-local.bat" /sc minute /mo 30 /f
echo.
echo Verify links any time:
echo   python "%BASE%\tools\check-links.py"
exit /b 0
