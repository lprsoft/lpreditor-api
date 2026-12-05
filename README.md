# LPReditor-engine API

API backend développée avec **FastAPI**, **OpenCV** et **EasyOCR** permettant la gestion sécurisée d'utilisateurs, l'envoi et le traitement d'images, ainsi que la détection et la lecture automatique de plaques d'immatriculation (LPR).

## Fonctionnalités principales

* **Authentification sécurisée.** Inscription avec hachage des mots de passe (`bcrypt`) et connexion par jetons **JWT** (`PyJWT`).
* **Traitement d'images OpenCV.** Redimensionnement automatique, compression optimisée et application de filtres interactifs (Niveaux de gris, Contours Canny, Contraste CLAHE).
* **Détection LPR & OCR.** Repérage des contours rectangulaires avec OpenCV et extraction des caractères alphanumériques avec **EasyOCR**.
* **Galerie & Recherche avancée.** Filtrage par date, recherche floue par numéro de plaque utilisant la **distance d'édition (Levenshtein)**, édition manuelle et exportation **CSV** compatible Excel.
* **Interface Web intégrée.** Page client HTML/JS servie directement par FastAPI pour tester toutes les fonctionnalités en temps réel.

---

## Architecture du projet

```text
fastapi/
├── .env                    # Variables d'environnement locales (non versionné)
├── .env.example            # Modèle de configuration des variables d'environnement
├── .gitignore              # Fichiers et dossiers ignorés par Git
├── requirements.txt        # Dépendances Python du projet
├── config.py               # Chargement et validation de la configuration (Pydantic)
├── database.py             # Connexion SQLite, création des tables et migrations
├── auth.py                 # Hachage bcrypt et gestion des jetons JWT
├── schemas.py              # Modèles de validation des données (Pydantic)
├── image_processor.py      # Algorithmes OpenCV et reconnaissance EasyOCR
├── main.py                 # Point d'entrée de l'application FastAPI
├── routers/                # Routes découpées par domaine fonctionnel
│   ├── __init__.py
│   ├── users.py            # Inscription, connexion (/login) et liste utilisateurs
│   └── images.py           # Upload, galerie, recherche, statistiques, CSV et suppression
├── static/                 # Interface utilisateur Web
│   └── index.html          # Application front-end HTML/CSS/JS
└── images_utilisateurs/    # Stockage local des images traitées (généré automatiquement)
```

---

## Installation et démarrage

### 1. Cloner le dépôt
```bash
git clone https://github.com
cd lpreditor-api
```

### 2. Créer et activer l'environnement virtuel
Sous **Windows (PowerShell)** :
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Sous **Linux / macOS** :
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```
*(Note : Au premier lancement, EasyOCR téléchargera automatiquement ses modèles de reconnaissance).*

### 4. Configurer les variables d'environnement
Copie le fichier modèle `.env.example` vers un fichier `.env` :
```powershell
Copy-Item .env.example .env
```

Génère une clé secrète unique pour les jetons JWT :
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```
Colle cette clé dans ton fichier `.env` à la ligne `SECRET_KEY=...`.

### 5. Lancer le serveur de développement
```bash
fastapi dev main.py
```

* **Interface Web complète :** `http://127.0.0.1:8000`
* **Documentation interactive Swagger :** `http://127.0.0`

---

## Documentation des routes API

### Utilisateurs & Authentification

| Méthode | Endpoint | Accès | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/users/` | Public | Créer un nouveau compte utilisateur (`username`, `email`, `password`). |
| `POST` | `/login/` | Public | Authentifier un utilisateur et récupérer un jeton `Bearer` JWT. |
| `GET` | `/users/` | Public | Lister les utilisateurs enregistrés. |

### Images, LPR & Statistiques (Protégées par JWT)
Toutes les routes ci-dessous nécessitent l'en-tête HTTP `Authorization: Bearer <votre_token>`.

| Méthode | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/users/me/upload-image/` | Envoyer une image, appliquer un filtre OpenCV (`none`, `lpr`, `grayscale`, `edges`, `clahe`) et détecter la plaque. |
| `GET` | `/users/me/images/` | Récupérer les images de l'utilisateur. Paramètres optionnels : `?plate=...`, `?max_distance=2`, `?date=YYYY-MM-DD`. |
| `PATCH` | `/users/me/images/{image_id}` | Corriger manuellement le numéro de plaque enregistré pour une image. |
| `DELETE` | `/users/me/images/{image_id}` | Supprimer une image de la base SQLite et du disque dur. |
| `GET` | `/users/me/stats/` | Obtenir les statistiques (total images, plaques identifiées, captures du jour). |
| `GET` | `/users/me/images/export-csv/` | Télécharger l'historique complet au format CSV (séparateur `;`, compatible Excel). |
