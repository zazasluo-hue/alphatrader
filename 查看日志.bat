@echo off
cd /d C:\trading\logs
for /f "delims=" %%i in ('dir /b /od *.log 2^>nul') do set latest=%%i
if defined latest (
    notepad %latest%
) else (
    echo 暂无日志文件
    pause
)