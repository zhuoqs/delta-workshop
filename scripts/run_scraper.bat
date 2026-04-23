@echo off
chcp 65001 >nul
echo ====================================
echo  三角洲行动游戏数据采集
echo ====================================
echo.

cd /d "%~dp0"

REM 激活虚拟环境并运行爬虫
call ..\..\tools\python\envs\playwright-env\Scripts\python.exe scraper_final_v4.py

REM 等待爬虫完成
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] 爬虫执行失败
    pause
    exit /b 1
)

REM 运行数据清洗
call ..\..\tools\python\envs\playwright-env\Scripts\python.exe clean_final.py

if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] 数据清洗失败
    pause
    exit /b 1
)

echo.
echo ====================================
echo  数据采集完成!
echo ====================================
echo.
