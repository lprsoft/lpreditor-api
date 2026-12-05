



import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from config import settings
from database import init_db
from routers import users, images

app = FastAPI(title="LPReditor-engine")

os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs("static", exist_ok=True)
init_db()

app.mount("/images", StaticFiles(directory=settings.upload_dir), name="images")

# Page d'accueil HTML
@app.get("/")
def read_index():
    return FileResponse("static/index.html")

# Branchement des routes API
app.include_router(users.router)
app.include_router(images.router)

