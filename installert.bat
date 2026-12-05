@echo off
echo === Creation de l'environnement virtuel Python ===
python -m venv venv

echo === Activation de l'environnement ===
call venv\Scripts\activate.bat

echo === Installation de FastAPI et Uvicorn ===
pip install fastapi "uvicorn[standard]" pydantic[email]

echo.
echo Installation terminee avec succes !
pause
