@echo off
call "D:\ProgramFiles\bin\o4w_env.bat"
call "D:\ProgramFiles\bin\qt5_env.bat"
call "D:\ProgramFiles\bin\py3_env.bat"

@echo on
"D:\ProgramFiles\apps\Python312\Scripts\pyrcc5.exe" -o resources.py resources.grc
pause