@echo off
rem Draft-aware team run: seat 2, my picks forced in, opponents' picks excluded. Low priority, one simulation at a time.
set S=C:\Cobblemon\reports\rerun_status.txt
set PY=C:\Cobblemon\.venv\Scripts\python.exe
set PYTHONIOENCODING=utf-8
cd /d C:\Cobblemon\app
echo [%date% %time%] draft run: teams (seat 2, draft state) start >> %S%
%PY% -m cobbledraft.cli teams --use-draft-state > C:\Cobblemon\reports\draft_seat2_teams.log 2>&1
echo [%date% %time%] draft run: teams done (exit %errorlevel%), next-pick advice start >> %S%
%PY% -m cobbledraft.cli draft > C:\Cobblemon\reports\draft_seat2_nextpick.log 2>&1
echo [%date% %time%] draft run done (exit %errorlevel%) >> %S%
