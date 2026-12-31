@echo off
rem Remaining checks, team check first (draft pick tonight). One simulation at a time, low priority.
set S=C:\Cobblemon\reports\rerun_status.txt
set PY=C:\Cobblemon\.venv\Scripts\python.exe
set PYTHONIOENCODING=utf-8
cd /d C:\Cobblemon\app
echo [%date% %time%] checks: verify best team >> %S%
%PY% -m cobbledraft.cli verify-best > C:\Cobblemon\reports\check_4_verify_best.log 2>&1
echo [%date% %time%] checks: ai strength >> %S%
%PY% -m cobbledraft.cli ai-strength > C:\Cobblemon\reports\check_3_ai_strength.log 2>&1
echo [%date% %time%] checks done, contingency start >> %S%
%PY% -m cobbledraft.cli contingency --games 20 > C:\Cobblemon\reports\contingency_run.log 2> C:\Cobblemon\reports\contingency_run.err
echo [%date% %time%] contingency done (exit %errorlevel%) >> %S%
