@echo off
rem Rerun after team-aware move swaps: 1) team catalogue  2) draft contingency (uses the new catalogue)
cd /d C:\Cobblemon\app
set PYTHONIOENCODING=utf-8
echo [%date% %time%] catalogue start > C:\Cobblemon\reports\rerun_status.txt
C:\Cobblemon\.venv\Scripts\python.exe -m cobbledraft.cli teams > C:\Cobblemon\reports\teams_run.log 2> C:\Cobblemon\reports\teams_run.err
echo [%date% %time%] catalogue done (exit %errorlevel%), contingency start >> C:\Cobblemon\reports\rerun_status.txt
C:\Cobblemon\.venv\Scripts\python.exe -m cobbledraft.cli contingency --games 30 > C:\Cobblemon\reports\contingency_run.log 2> C:\Cobblemon\reports\contingency_run.err
echo [%date% %time%] contingency done (exit %errorlevel%) >> C:\Cobblemon\reports\rerun_status.txt
