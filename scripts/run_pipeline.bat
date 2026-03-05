@echo off
title SignalPulse Pipeline
cd /d "D:\signalpulse"
echo.
echo ============================================================
echo  SIGNALPULSE PIPELINE -- %date% %time%
echo ============================================================
echo.
echo [1/4] Fetching signals...
python engine\pipeline.py
if errorlevel 1 ( echo ERROR in pipeline. Check logs\errors.log & pause & exit /b 1 )
echo.
echo [2/4] Building pages...
python generator\builder.py
if errorlevel 1 ( echo ERROR in builder. Check logs\errors.log & pause & exit /b 1 )
echo.
echo [3/4] Building sitemap...
python generator\sitemap.py
echo.
echo [4/4] Deploying to GitHub...
call scripts\deploy.bat
echo.
echo ============================================================
echo  DONE. Site will be live in ~60 seconds.
echo ============================================================
pause