@echo off
REM ============================================================
REM  GTV Stock - construction (Windows)
REM    dist\GTVStock.exe                 : exécutable unique (portable)
REM    dist\GTVStock\                    : version « dossier » (démarrage rapide)
REM    dist\GTVStock-Setup-<version>.exe : installateur (si Inno Setup 6 est installé)
REM  Prérequis de BUILD uniquement : Python 3.12 (ou uv), Node.js 18+, Inno Setup 6 (facultatif)
REM ============================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "VENV=backend\.venv"
set "PY=%VENV%\Scripts\python.exe"

if not exist "%PY%" (
    echo [1/7] Creation de l'environnement Python...
    where uv >nul 2>nul
    if not errorlevel 1 (
        uv venv --python 3.12 "%VENV%" || goto :erreur
        uv pip install --python "%PY%" -r backend\requirements.txt || goto :erreur
    ) else (
        py -3.12 -m venv "%VENV%" 2>nul || python -m venv "%VENV%" || goto :erreur
        "%PY%" -m pip install --upgrade pip || goto :erreur
        "%PY%" -m pip install -r backend\requirements.txt || goto :erreur
    )
) else (
    echo [1/7] Environnement Python present.
)

echo [2/7] Icone de l'application...
"%PY%" assets\generate_icon.py || goto :erreur

echo [3/7] Tests backend...
pushd backend
"..\%PY%" -m pytest -q || (popd & goto :erreur)
popd

echo [4/7] Compilation du frontend...
REM npm ci vide node_modules : impossible si le serveur de dev (Vite/esbuild) du projet tourne
powershell -NoProfile -Command "$d = (Resolve-Path 'frontend').Path; if (Get-CimInstance Win32_Process -Filter \"Name='esbuild.exe'\" | Where-Object { $_.ExecutablePath -like ($d + '*') }) { exit 1 } else { exit 0 }"
if errorlevel 1 (
    echo *** Le serveur de developpement ^(npm run dev^) est en cours : arretez-le ^(Ctrl+C^) puis relancez build.bat.
    goto :erreur
)
pushd frontend
call npm ci || (popd & goto :erreur)
call npm run build || (popd & goto :erreur)
popd

echo [5/7] Generation de l'executable unique...
"%PY%" -m PyInstaller gtvstock.spec --noconfirm --clean || goto :erreur

echo [6/7] Generation de la version dossier (installateur)...
"%PY%" -m PyInstaller gtvstock-onedir.spec --noconfirm || goto :erreur

echo [7/7] Installateur Windows...
for /f "usebackq delims=" %%v in (`%PY% -c "import sys; sys.path.insert(0, 'backend'); from app import __version__; print(__version__)"`) do set "VERSION=%%v"
set "ISCC="
for %%c in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe") do (
    if not defined ISCC if exist "%%~c" set "ISCC=%%~c"
)
if not defined ISCC for /f "delims=" %%c in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%c"
if defined ISCC (
    "%ISCC%" /Q /DAppVersion=%VERSION% installer\gtvstock.iss || goto :erreur
    set "INSTALLATEUR=dist\GTVStock-Setup-%VERSION%.exe"
) else (
    echo     Inno Setup 6 introuvable : installateur non genere.
    echo     Pour l'obtenir : winget install JRSoftware.InnoSetup   puis relancez build.bat.
    set "INSTALLATEUR=(non genere)"
)

echo.
echo ============================================================
echo  Termine - version %VERSION%
echo    Executable unique : dist\GTVStock.exe
echo    Version dossier   : dist\GTVStock\GTVStock.exe
echo    Installateur      : %INSTALLATEUR%
echo ============================================================
endlocal
exit /b 0

:erreur
echo.
echo *** ECHEC DE LA CONSTRUCTION (voir les messages ci-dessus) ***
endlocal
exit /b 1
