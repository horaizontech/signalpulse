@echo off
title SignalPulse Schedule Task
schtasks /create /tn "SignalPulse Daily" /tr "cmd /c \"D:\signalpulse\scripts\run_pipeline.bat\"" /sc daily /st 08:00 /f
if errorlevel 1 ( echo Run as Administrator. ) else ( echo [OK] Scheduled daily at 8:00 AM )
pause