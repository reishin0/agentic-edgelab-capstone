@echo off
rem Copyright (c) 2026 Reishin. All rights reserved.
setlocal
pushd "%~dp0.." || goto :error_without_directory

if not "%~2"=="" (
    echo Usage: %~nx0 [new-journal-path]
    goto :error
)
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto :error
)

".venv\Scripts\python.exe" -m pip install -e ".[research]" || goto :error
if "%~1"=="" (
    ".venv\Scripts\python.exe" -B -m edgelab.capstone demo || goto :error
) else (
    ".venv\Scripts\python.exe" -B -m edgelab.capstone --journal "%~1" demo || goto :error
)
".venv\Scripts\python.exe" -B -m edgelab.dashboard --demo || goto :error
popd
exit /b 0

:error
popd
:error_without_directory
echo EdgeLab demo failed. See the error above.
pause
exit /b 1
