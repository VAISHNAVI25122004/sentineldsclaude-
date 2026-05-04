@echo off
echo.
echo  ================================
echo   Sentinel-DS Starting Up...
echo  ================================
echo.

REM Check Docker is running
docker info > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running.
    echo Please start Docker Desktop and try again.
    pause
    exit /b 1
)

echo [1/3] Building containers...
docker-compose build

echo [2/3] Starting services...
docker-compose up -d

echo [3/3] Waiting for services to be ready...
timeout /t 15 /nobreak > nul

echo.
echo  ================================
echo   Sentinel-DS is Ready!
echo  ================================
echo.
echo  API:       http://localhost:8000
echo  API Docs:  http://localhost:8000/docs
echo  Dashboard: http://localhost:8501
echo.

REM Open browser
start http://localhost:8501

pause
