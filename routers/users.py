import sqlite3
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from database import get_db
from schemas import UserCreate
from auth import hash_password, verify_password, create_access_token

router = APIRouter(tags=["Utilisateurs & Connexion"])

@router.post("/users/", status_code=201)
def create_user(user: UserCreate, conn: sqlite3.Connection = Depends(get_db)):
    hashed_pwd = hash_password(user.password)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (user.username, user.email, hashed_pwd)
        )
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=400,
            detail="Ce nom d'utilisateur ou cet e-mail existe déjà."
        )
    
    return {
        "id": user_id,
        "username": user.username,
        "email": user.email,
        "message": "Compte créé avec succès"
    }

@router.post("/login/")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    conn: sqlite3.Connection = Depends(get_db)
):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, password FROM users WHERE email = ? OR username = ?",
        (form_data.username, form_data.username)
    )
    user = cursor.fetchone()

    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(
            status_code=401,
            detail="Identifiant ou mot de passe incorrect."
        )

    access_token = create_access_token(user_id=user["id"])
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/")
def get_users(conn: sqlite3.Connection = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email FROM users")
    rows = cursor.fetchall()
    return [dict(row) for row in rows]
