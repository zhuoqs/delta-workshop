@echo off
REM ===========================================
REM Delta Workshop 数据同步脚本
REM 将爬取的最新数据推送到 Gitee CDN
REM ===========================================

echo [%date% %time%] 开始同步数据...

cd /d "%~dp0.github-sync"

REM 复制最新数据
echo 复制最新数据文件...
copy /Y ..\data\manufacture.json data\ >nul 2>&1
copy /Y ..\data\exchange_compact.json data\ >nul 2>&1
copy /Y ..\data\bullet_bag.json data\ >nul 2>&1

REM 检查是否有变更
git status --porcelain > ..\data\sync_status.txt
for %%F in (..\data\sync_status.txt) do set size=%%~zF
if %size%==0 (
    echo [%date% %time%] 没有数据变更，跳过推送
    del ..\data\sync_status.txt
    exit /b 0
)

REM 添加变更
git add -A

REM 提交
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do set today=%%c-%%a-%%b
git commit -m "Data sync - %today%"

REM 推送到 Gitee
echo 推送到 Gitee...
git remote set-url origin https://zhuoqs:f874e755e273d22bb73507f8f60de173@gitee.com/zhuoqs/delta-workshop.git
git push origin master

if %errorlevel%==0 (
    echo [%date% %time%] 同步成功！
) else (
    echo [%date% %time%] 同步失败，请检查网络和认证
    pause
)

del ..\data\sync_status.txt
