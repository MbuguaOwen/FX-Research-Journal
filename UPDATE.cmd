@echo off
setlocal
pushd "%~dp0"
set "PY=..\Expansion Review and Shadow\Shadow_trial\runtime\python.exe"
if not exist "%PY%" (
  echo Local research installation is unavailable. The archive still opens in index.html.
  popd
  exit /b 2
)
"%PY%" -E -s -B tools\update.py %*
set "RC=%ERRORLEVEL%"
popd
exit /b %RC%
