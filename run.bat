@echo off
if /I "%~1"=="assembler" goto assembler
if /I "%~1"=="interpreter" goto interpreter
echo Usage: run.bat assembler source.csv output.bin [--test]
echo        run.bat interpreter program.bin dump.json start end
exit /b 2

:assembler
shift
python -m src.assembler "%~1" "%~2" %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%

:interpreter
shift
python -m src.interpreter "%~1" "%~2" %3 %4 %5 %6 %7 %8 %9
exit /b %errorlevel%
