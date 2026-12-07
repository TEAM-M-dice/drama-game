@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================
echo    戲劇系生存指南 - 啟動工具
echo ==========================================
echo.
where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py"
) else (
    set "PY=python"
)
echo [1/2] 安裝／確認必要套件...
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo 套件安裝失敗。請確認已安裝 Python，並且電腦可以連線網路。
    pause
    exit /b 1
)
echo.
echo [2/2] 啟動 Flask 遊戲伺服器...
echo 啟動後請用 Chrome 開啟 http://127.0.0.1:5000
echo 請保持此視窗開啟；關閉視窗會停止遊戲伺服器。
echo.
%PY% app.py
echo.
echo 遊戲伺服器已停止。
pause
