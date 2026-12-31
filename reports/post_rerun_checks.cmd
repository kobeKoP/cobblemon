@echo off
rem Proof checks after the rerun: 1) log audit of the new teams  2) second opinion on AI decisions
rem 3) pro AI vs deeper search  4) is the #1 team locally optimal. One simulation at a time, low priority.
set S=C:\Cobblemon\reports\rerun_status.txt
set PY=C:\Cobblemon\.venv\Scripts\python.exe
set PYTHONIOENCODING=utf-8
rem (no wait: the checks run first, the contingency plan after them)
cd /d C:\Cobblemon\app
echo [%date% %time%] checks: log audit start >> %S%
%PY% -m cobbledraft.cli log-audit --games 6 --opponents 3 > C:\Cobblemon\reports\check_1_log_audit.log 2>&1
set LAST=
for /f "delims=" %%d in ('dir /b /ad /o-n C:\Cobblemon\reports\battle_logs') do if not defined LAST set "LAST=%%d"
echo [%date% %time%] checks: second opinion on battle_logs\%LAST% >> %S%
%PY% -m cobbledraft.analysis.second_opinion C:\Cobblemon\reports\battle_logs\%LAST% 60 0.25 6 > C:\Cobblemon\reports\check_2_second_opinion.log 2>&1
echo [%date% %time%] checks: ai strength >> %S%
%PY% -m cobbledraft.cli ai-strength > C:\Cobblemon\reports\check_3_ai_strength.log 2>&1
echo [%date% %time%] checks: verify best team >> %S%
%PY% -m cobbledraft.cli verify-best > C:\Cobblemon\reports\check_4_verify_best.log 2>&1
echo [%date% %time%] checks done, contingency start >> %S%
%PY% -m cobbledraft.cli contingency --games 20 > C:\Cobblemon\reports\contingency_run.log 2> C:\Cobblemon\reports\contingency_run.err
echo [%date% %time%] contingency done (exit %errorlevel%) >> %S%
