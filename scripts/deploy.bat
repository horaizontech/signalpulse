@echo off
cd /d "D:\signalpulse"
git add site\ data\published\ data\archive\ site\sitemap.xml site\signals_index.json
git commit -m "SignalPulse update: %date% %time%"
git push origin main
if errorlevel 1 ( echo Push failed. Run setup_github.bat first. ) else ( echo [OK] Deployed to GitHub )