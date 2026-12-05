import cv2
import numpy as np
import easyocr

# Initialisation unique du lecteur OCR (français et anglais) au démarrage
reader = easyocr.Reader(['fr', 'en'], gpu=False)


# Liste blanche stricte : uniquement lettres majuscules et chiffres
PLATE_ALLOWLIST = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

def detect_and_read_plates(img: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Repère les zones rectangulaires et lit le texte avec EasyOCR."""
    annotated_img = img.copy()
    detected_texts = []

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.bilateralFilter(gray, 11, 17, 17)
    edged = cv2.Canny(blurred, 30, 200)

    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:15]

    plate_found = False

    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.018 * peri, True)

        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(approx)
            aspect_ratio = w / float(h)

            if 2.0 <= aspect_ratio <= 5.5 and w > 60:
                roi = gray[y:y+h, x:x+w]
                # Application de l'allowlist lors de la lecture du rectangle
                ocr_results = reader.readtext(roi, detail=0, allowlist=PLATE_ALLOWLIST)
                text = "".join(ocr_results).replace(" ", "").upper()

                if len(text) >= 4:
                    plate_found = True
                    detected_texts.append(text)
                    cv2.rectangle(annotated_img, (x, y), (x + w, y + h), (0, 255, 0), 3)
                    cv2.putText(
                        annotated_img, text, (x, max(y - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2
                    )

    # Plan B : Si aucun rectangle strict n'a été isolé
    if not plate_found:
        # Application de l'allowlist sur l'image complète
        full_results = reader.readtext(img, allowlist=PLATE_ALLOWLIST)
        for (bbox, text, prob) in full_results:
            clean_text = text.replace(" ", "").upper()
            if prob > 0.4 and len(clean_text) >= 4:
                detected_texts.append(clean_text)
                top_left = tuple(map(int, bbox[0]))
                bottom_right = tuple(map(int, bbox[2]))
                cv2.rectangle(annotated_img, top_left, bottom_right, (0, 200, 255), 2)
                cv2.putText(
                    annotated_img, clean_text, (top_left[0], max(top_left[1] - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2
                )

    return annotated_img, detected_texts




def process_and_save_image(
    file_bytes: bytes,
    output_path: str,
    filter_type: str = "none",
    max_size: int = 1200,
    quality: int = 85
) -> dict:
    np_arr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if img is None:
        raise ValueError("Fichier image invalide ou corrompu.")

    height, width = img.shape[:2]

    if max(height, width) > max_size:
        scale = max_size / max(height, width)
        img = cv2.resize(img, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)
        height, width = img.shape[:2]

    detected_texts = []

    if filter_type == "grayscale":
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        img = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    elif filter_type == "edges":
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        img = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)

    elif filter_type == "clahe":
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        img = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)

    elif filter_type == "lpr":
        img, detected_texts = detect_and_read_plates(img)

    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    if not cv2.imwrite(output_path, img, encode_params):
        raise IOError("Erreur lors de l'enregistrement de l'image avec OpenCV.")

    return {
        "width": width,
        "height": height,
        "filter_applied": filter_type,
        "detected_texts": detected_texts
    }
