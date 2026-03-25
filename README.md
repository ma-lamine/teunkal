# 🎬 Teunkal – Résumeur de vidéos YouTube

> Application web Flask qui génère automatiquement des résumés structurés de vidéos YouTube grâce à l'IA (Claude Haiku), disponibles en français et en anglais.

**Projet d'examen DEVNET – Licence 3 Réseaux et Informatique – ISI Keur Massar**

---

## 📋 Problème résolu

Regarder une longue vidéo YouTube pour en extraire l'essentiel prend du temps. **Teunkal** résout ce problème en :

- Extrayant automatiquement le transcript d'une vidéo YouTube
- Envoyant ce contenu à un modèle IA (Claude Haiku d'Anthropic)
- Retournant un résumé structuré (FR + EN) avec des points clés
- Stockant les résumés en base de données pour une consultation ultérieure

---

## 🏗️ Architecture du système

```
┌─────────────────────────────────────────────────────┐
│                  Réseau Docker : teunkal_net         │
│                                                       │
│  ┌───────────────────┐      ┌─────────────────────┐  │
│  │   teunkal_app     │      │    teunkal_db        │  │
│  │  (Flask/Gunicorn) │─────▶│   (PostgreSQL 16)   │  │
│  │   Port: 5000      │      │   Port: 5432         │  │
│  └────────┬──────────┘      └─────────────────────┘  │
│           │                                           │
└───────────┼───────────────────────────────────────────┘
            │ (HTTP externe)
            ▼
   Utilisateur (navigateur)
            │
            ├──▶ YouTube Data API v3  (métadonnées vidéo)
            ├──▶ YouTube Transcript API (sous-titres)
            └──▶ Anthropic API (résumé IA)
```

### Aspect réseau

- **Réseau Docker bridge `teunkal_net`** : isole les services et permet la communication par nom de service (`db`, `app`)
- L'application Flask contacte PostgreSQL via le hostname `db:5432` — résolution DNS interne Docker
- Les appels aux APIs externes (YouTube, Anthropic) sortent du conteneur vers Internet
- Le port 5000 est exposé vers l'hôte pour l'accès navigateur

---

## 🛠️ Technologies utilisées

| Couche | Technologie | Rôle |
|---|---|---|
| Backend | Flask 3 + Gunicorn | Serveur web WSGI |
| ORM | Flask-SQLAlchemy | Mapping objet-relationnel |
| Base de données | PostgreSQL 16 | Stockage des résumés |
| Conteneurisation | Docker + Docker Compose | Isolation et déploiement |
| IA | Claude Haiku (Anthropic) | Génération des résumés |
| Données YouTube | YouTube Data API v3 | Métadonnées vidéo |
| Transcripts | youtube-transcript-api | Extraction des sous-titres |
| CI/CD | GitHub Actions | Build & push automatique |
| Registry | Docker Hub | Distribution de l'image |
| Frontend | HTML/CSS/JS (Vanilla) | Interface utilisateur |

---

## 🚀 Installation et démarrage rapide

### Prérequis

- [Docker](https://docs.docker.com/get-docker/) ≥ 24
- [Docker Compose](https://docs.docker.com/compose/) v2
- (Optionnel) Clés API : [YouTube Data API v3](https://console.cloud.google.com) et [Anthropic](https://console.anthropic.com)

### 1. Cloner le dépôt

```bash
git clone https://github.com/VOTRE_USERNAME/teunkal.git
cd teunkal
```

### 2. Configurer les variables d'environnement

```bash
cp .env.example .env
# Éditez .env avec vos clés API
```

Contenu minimal du `.env` :

```env
POSTGRES_DB=teunkal_db
POSTGRES_USER=teunkal
POSTGRES_PASSWORD=teunkal_pass
SECRET_KEY=votre-cle-secrete
YOUTUBE_API_KEY=votre-cle-youtube   # optionnel mais recommandé
ANTHROPIC_API_KEY=votre-cle-claude  # optionnel mais recommandé
```

> **Sans clés API**, l'application fonctionne en mode dégradé : les métadonnées YouTube et les résumés IA ne seront pas disponibles.

### 3. Lancer avec Docker Compose

```bash
docker compose up -d
```

L'application est accessible sur : **http://localhost:5000**

### 4. Vérifier le statut

```bash
# Voir les conteneurs
docker compose ps

# Logs de l'application
docker compose logs -f app

# Health check
curl http://localhost:5000/health
```

### 5. Arrêter

```bash
docker compose down        # arrêt
docker compose down -v     # arrêt + suppression des volumes
```

---

## 🐳 Utilisation de l'image Docker Hub

```bash
docker pull VOTRE_USERNAME/teunkal:latest
```

---

## 📁 Structure du projet

```
teunkal/
├── app/
│   ├── __init__.py          # Factory Flask
│   ├── config.py            # Configuration
│   ├── extensions.py        # SQLAlchemy
│   ├── models.py            # Modèle Summary (PostgreSQL)
│   ├── routes.py            # Endpoints Flask
│   ├── services.py          # YouTube API + Transcript + IA
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   └── detail.html
│   └── static/
│       ├── css/style.css
│       └── js/main.js
├── tests/
│   └── test_app.py          # Tests pytest
├── .github/
│   └── workflows/
│       └── ci-cd.yml        # Pipeline CI/CD
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── wsgi.py
├── .env.example
└── README.md
```

---

## 🔌 API REST

| Méthode | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Page d'accueil + liste des résumés |
| `POST` | `/summarize` | Créer un résumé (body JSON : `{"url": "..."}`) |
| `GET` | `/summary/<id>` | Page détail d'un résumé |
| `DELETE` | `/summary/<id>` | Supprimer un résumé |
| `GET` | `/api/summaries` | Liste JSON des résumés |
| `GET` | `/health` | Health check (statut DB) |

### Exemple d'appel API

```bash
curl -X POST http://localhost:5000/summarize \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}'
```

---

## ⚙️ CI/CD – GitHub Actions

Le pipeline se déclenche à chaque push sur `main` :

1. **Tests** : lance `pytest` avec PostgreSQL en service GitHub Actions
2. **Build** : construit l'image Docker
3. **Push** : publie l'image sur Docker Hub (`latest` + tag SHA)

### Configuration des secrets GitHub

Dans `Settings > Secrets and variables > Actions`, ajouter :

| Secret | Valeur |
|---|---|
| `DOCKER_HUB_USERNAME` | Votre nom d'utilisateur Docker Hub |
| `DOCKER_HUB_TOKEN` | Token d'accès Docker Hub |

---

## 🧪 Tests locaux

```bash
# Installer les dépendances de dev
pip install -r requirements.txt pytest

# Lancer les tests (nécessite PostgreSQL)
pytest tests/ -v
```

---

## 👤 Auteur

**Malamine** – L3 Réseaux et Informatique – ISI Keur Massar, Dakar, Sénégal

---

## 📄 Licence

MIT
