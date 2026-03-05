@echo off
title SignalPulse GitHub Setup
cd /d "D:\signalpulse"
echo.
echo Create an EMPTY repo on github.com first (no README, no license).
echo Then paste the URL below (https://github.com/yourname/signalpulse.git)
echo.
set /p REPO_URL=GitHub repo URL: 
if "%REPO_URL%"=="" ( echo No URL entered. & pause & exit /b 1 )
git remote remove origin >nul 2>&1
git remote add origin %REPO_URL%
git branch -M main
git add .
git commit -m "SignalPulse: initial deploy"
git push -u origin main
if errorlevel 1 ( echo Push failed. Check URL and GitHub login. ) else ( echo [OK] Connected to GitHub! Now set up Cloudflare Pages pointing to the 'site' folder. )
pause