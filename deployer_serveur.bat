@echo off
set "TARGET_DIR=D:\Programmation\LPReditor-engine\fastapi"

echo === 1. Creation de l'architecture des dossiers ===
if not exist "%TARGET_DIR%" mkdir "%TARGET_DIR%"
cd /d "%TARGET_DIR%"

echo === 2. Creation du fichier serveur main.py ===
(
echo import sqlite3
echo from fastapi import FastAPI, HTTPException
echo from pydantic import BaseModel, EmailStr
echo.
echo app = FastAPI^(title="API Utilisateurs"^)
echo.
echo DB_NAME = "utilisateurs.db"
echo.
echo def init_db^(^):
echo     conn = sqlite3.connect^(DB_NAME^)
echo     cursor = conn.cursor^(^)
echo     cursor.execute^("""
echo         CREATE TABLE IF NOT EXISTS users ^(
echo             id INTEGER PRIMARY KEY AUTOINCREMENT,
echo             username TEXT NOT NULL UNIQUE,
echo             email TEXT NOT NULL UNIQUE,
echo             password TEXT NOT NULL
echo         ^)
echo     """^)
echo     conn.commit^(^)
echo     conn.close^(^)
echo.
echo init_db^(^)
echo.
echo class UserCreate^(BaseModel^):
echo     username: str
echo     email: EmailStr
echo     password: str
echo.
echo @app.post^("/users/", status_code=201^)
echo def create_user^(user: UserCreate^):
echo     conn = sqlite3.connect^(DB_NAME^)
echo     cursor = conn.cursor^(^)
echo     try:
echo         cursor.execute^(
echo             "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
echo             ^(user.username, user.email, user.password^)
echo         ^)
echo         conn.commit^(^)
echo         user_id = cursor.lastrowid
echo     except sqlite3.IntegrityError:
echo         conn.close^(^)
echo         raise HTTPException^(
echo             status_code=400,
echo             detail="Ce nom d'utilisateur ou cet e-mail existe deja."
echo         ^)
echo     conn.close^(^)
echo     return ^{
echo         "id": user_id,
echo         "username": user.username,
echo         "email": user.email,
echo         "message": "Compte cree avec succes"
echo     ^}
) > main.py

echo === 3. Creation du script de demarrage demarrer.bat ===
(
echo @echo off
echo cd /d "%%~dp0"
echo call venv\Scripts\activate.bat
echo echo === Demarrage du serveur FastAPI ===
echo echo Interface de test : http://127.0.0
echo uvicorn main:app --reload
echo pause
) > demarrer.bat

echo === 4. Creation de l'environnement virtuel Python ===
python -m venv venv

echo === 5. Installation des bibliotheques ===
call venv\Scripts\activate.bat
pip install fastapi "uvicorn[standard]" pydantic[email]

echo.
echo ===================================================
echo Installation terminee dans :
echo %TARGET_DIR%
echo ===================================================
pause
