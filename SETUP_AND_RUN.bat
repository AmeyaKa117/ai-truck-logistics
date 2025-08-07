@echo off
REM SAVE THIS AS: U:\Ricardo Project\SETUP_AND_RUN.bat
REM This will setup everything and run the MVP!

title Truck Damage Detection MVP - Setup and Run

echo ==========================================
echo   TRUCK DAMAGE DETECTION MVP
echo   Complete Setup and Runner
echo ==========================================
echo.

cd /d "U:\Ricardo Project"

REM Check if venv exists, create if not
echo Checking Backend Setup...
if not exist "Backend\venv" (
    echo Creating Python virtual environment...
    cd Backend
    python -m venv venv
    cd ..
    echo Virtual environment created!
) else (
    echo Virtual environment exists!
)

REM Install backend requirements
echo.
echo Installing Backend Dependencies...
if not exist "Backend\venv\Lib\site-packages\fastapi" (
    echo Installing packages this may take 5-10 minutes...
    call Backend\venv\Scripts\activate.bat
    
    echo Installing FastAPI and core packages...
    pip install fastapi uvicorn python-multipart >nul 2>&1
    
    echo Installing image processing packages...
    pip install Pillow numpy opencv-python-headless >nul 2>&1
    
    echo Installing AI/ML packages this will take time...
    pip install torch torchvision ultralytics >nul 2>&1
    
    echo Installing OCR package...
    pip install easyocr >nul 2>&1
    
    echo Installing additional packages...
    pip install scikit-image scipy sqlalchemy >nul 2>&1
    
    echo All packages installed!
    deactivate
) else (
    echo Backend packages already installed!
)

REM Check frontend
echo.
echo Checking Frontend Setup...
if not exist "frontend\node_modules" (
    if not exist "frontend" (
        echo Creating React app this takes 2-3 minutes...
        call npx create-react-app frontend
    )
    echo Installing frontend dependencies...
    cd frontend
    call npm install axios
    cd ..
    echo Frontend ready!
) else (
    echo Frontend already set up!
)

REM Create test images directory
if not exist "test_images" (
    mkdir test_images
    echo Created test_images folder
)

REM Start the servers
echo.
echo ==========================================
echo   STARTING SERVERS
echo ==========================================
echo.

REM Start Backend
echo Starting Backend Server...
start "Backend Server - Port 8000" /D "U:\Ricardo Project\Backend" cmd /k "venv\Scripts\activate && python app.py"

REM Wait a bit
timeout /t 5 /nobreak > nul

REM Start Frontend
echo Starting Frontend Server...
start "Frontend Server - Port 3000" /D "U:\Ricardo Project\frontend" cmd /k "npm start"

echo.
echo ==========================================
echo   MVP IS RUNNING!
echo ==========================================
echo.
echo Backend API: http://localhost:8000
echo Frontend UI: http://localhost:3000 opens automatically
echo API Docs:    http://localhost:8000/docs
echo.
echo Test images location: U:\Ricardo Project\test_images\
echo.
echo IMPORTANT REMINDERS:
echo 1. Replace App.js and App.css in frontend\src\
echo 2. Use test images for demo
echo 3. Wait 30 seconds for frontend to fully load
echo.
echo To stop: Close all command windows
echo.
pause