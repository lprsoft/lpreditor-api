@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
echo === Demarrage du serveur FastAPI ===
echo Interface de test : http://127.0.0
uvicorn main:app --reload
pause
