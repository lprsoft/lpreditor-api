import os
import re
import sqlite3
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from config import settings
from database import get_db
from auth import get_current_user
from image_processor import process_and_save_image
from schemas import PlateUpdate
# En haut de routers/images.py, ajoute cet import :
from datetime import datetime
# En haut de routers/images.py, ajoute ces imports :
import csv
import io
from fastapi.responses import StreamingResponse





router = APIRouter(prefix="/users/me", tags=["Images Utilisateur"])

def normalize_plate(text: str) -> str:
    """Supprime les espaces, tirets et caractères spéciaux, et met en majuscules."""
    return re.sub(r'[^A-Z0-9]', '', text.upper())

def levenshtein_distance(s1: str, s2: str) -> int:
    """Calcule le nombre minimal de modifications entre deux chaînes."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]




@router.post("/upload-image/", status_code=201)
async def upload_user_image(
    file: UploadFile = File(...),
    filter_type: str = Form("none"),
    current_user_id: int = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Le fichier envoyé doit être une image.")

    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE id = ?", (current_user_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    unique_filename = f"user_{current_user_id}_{uuid.uuid4().hex}.jpg"
    file_path = os.path.join(settings.upload_dir, unique_filename)

    file_bytes = await file.read()
    try:
        metadata = process_and_save_image(file_bytes, file_path, filter_type=filter_type)
    except Exception:
        raise HTTPException(status_code=400, detail="Impossible de traiter ce fichier image.")

# Dans la route POST /upload-image/, génère l'horodatage et insère-le :
    texts_found = metadata.get("detected_texts", [])
    detected_plate_str = "".join(texts_found).replace(" ", "").upper()
    captured_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        "INSERT INTO user_images (user_id, filename, filepath, detected_plate, created_at) VALUES (?, ?, ?, ?, ?)",
        (current_user_id, file.filename, file_path, detected_plate_str, captured_at)
    )
    conn.commit()
    image_id = cursor.lastrowid

    return {
        "image_id": image_id,
        "user_id": current_user_id,
        "original_filename": file.filename,
        "saved_as": unique_filename,
        "dimensions": f"{metadata['width']}x{metadata['height']}",
        "filter_applied": metadata["filter_applied"],
        "detected_plate": detected_plate_str,
        "created_at": captured_at,
        "url": f"{settings.base_url}/images/{unique_filename}",
        "message": "Image traitée et enregistrée avec succès"
    }



@router.get("/stats/")
def get_my_stats(
    current_user_id: int = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db)
):
    cursor = conn.cursor()
    today_prefix = f"{datetime.now().strftime('%Y-%m-%d')}%"

    # 1. Nombre total d'images enregistrées
    cursor.execute(
        "SELECT COUNT(*) FROM user_images WHERE user_id = ?",
        (current_user_id,)
    )
    total_images = cursor.fetchone()[0]

    # 2. Nombre total d'images ayant une plaque identifiée
    cursor.execute(
        "SELECT COUNT(*) FROM user_images WHERE user_id = ? AND detected_plate != '' AND detected_plate IS NOT NULL",
        (current_user_id,)
    )
    total_plates = cursor.fetchone()[0]

    # 3. Nombre de plaques détectées aujourd'hui
    cursor.execute(
        "SELECT COUNT(*) FROM user_images WHERE user_id = ? AND created_at LIKE ? AND detected_plate != '' AND detected_plate IS NOT NULL",
        (current_user_id, today_prefix)
    )
    plates_today = cursor.fetchone()[0]

    return {
        "total_images": total_images,
        "total_plates": total_plates,
        "plates_today": plates_today
    }


@router.get("/images/")
def get_my_images(
    plate: Optional[str] = None,
    max_distance: int = 2,
    date: Optional[str] = None,
    current_user_id: int = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db)
):
    cursor = conn.cursor()

    if date and date.strip():
        cursor.execute(
            "SELECT id, filename, filepath, detected_plate, created_at FROM user_images WHERE user_id = ? AND created_at LIKE ? ORDER BY id DESC",
            (current_user_id, f"{date.strip()}%")
        )
    else:
        cursor.execute(
            "SELECT id, filename, filepath, detected_plate, created_at FROM user_images WHERE user_id = ? ORDER BY id DESC",
            (current_user_id,)
        )

    rows = cursor.fetchall()

    search_clean = normalize_plate(plate) if plate else ""
    images = []

    for row in rows:
        item = dict(row)
        filename_on_disk = os.path.basename(item["filepath"])
        item["url"] = f"{settings.base_url}/images/{filename_on_disk}"

        if search_clean:
            db_plate_clean = normalize_plate(item["detected_plate"] or "")
            if not db_plate_clean:
                continue

            if len(search_clean) < len(db_plate_clean):
                window = len(search_clean)
                dist = min(
                    levenshtein_distance(search_clean, db_plate_clean[i:i + window])
                    for i in range(len(db_plate_clean) - window + 1)
                )
            else:
                dist = levenshtein_distance(search_clean, db_plate_clean)

            if dist <= max_distance:
                item["match_distance"] = dist
                images.append(item)
        else:
            item["match_distance"] = 0
            images.append(item)

    if search_clean:
        images.sort(key=lambda x: x["match_distance"])

    return images



@router.delete("/images/{image_id}")
def delete_my_image(
    image_id: int,
    current_user_id: int = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db)
):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, filepath FROM user_images WHERE id = ? AND user_id = ?",
        (image_id, current_user_id)
    )
    image = cursor.fetchone()

    if not image:
        raise HTTPException(
            status_code=404,
            detail="Image introuvable ou non autorisée."
        )

    file_path = image["filepath"]
    if os.path.exists(file_path):
        os.remove(file_path)

    cursor.execute(
        "DELETE FROM user_images WHERE id = ? AND user_id = ?",
        (image_id, current_user_id)
    )
    conn.commit()

    return {"image_id": image_id, "message": "Image supprimée avec succès."}

# Tout en bas de routers/images.py, ajoute cette route :
@router.get("/images/export-csv/")
def export_my_images_csv(
    current_user_id: int = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db)
):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, detected_plate, created_at, filename, filepath FROM user_images WHERE user_id = ? ORDER BY id DESC",
        (current_user_id,)
    )
    rows = cursor.fetchall()

    # Création du fichier CSV en mémoire avec encodage compatible Excel (utf-8-sig)
    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=';')

    # En-têtes des colonnes
    writer.writerow(["ID", "Plaque détectée", "Date de capture", "Fichier original", "URL de l'image"])

    # Écriture de chaque ligne
    for row in rows:
        filename_on_disk = os.path.basename(row["filepath"])
        image_url = f"{settings.base_url}/images/{filename_on_disk}"
        writer.writerow([
            row["id"],
            row["detected_plate"] or "",
            row["created_at"] or "",
            row["filename"],
            image_url
        ])

    output.seek(0)
    filename_export = f"historique_plaques_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename_export}"}
    )
