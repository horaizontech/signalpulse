@echo off
title SignalPulse Bootstrap
cd /d "D:\signalpulse"
echo Installing dependencies...
pip install requests feedparser python-dateutil --quiet
echo [OK] Done. Now run: scripts\run_pipeline.bat
pause