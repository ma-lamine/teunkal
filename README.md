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
git clone https://github.com/ma-lamine/teunkal.git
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

À la première exécution, Docker **construit** l’image de l’app (`build: .` dans `docker-compose.yml`) puis démarre `db` et `app`.

Après une modification du code ou du `Dockerfile`, **reconstruire** l’image avant de relancer :

```bash
docker compose up -d --build
```

Ou, équivalent en deux étapes :

```bash
docker compose build
docker compose up -d
```

L'application est accessible sur : **http://localhost:5000**

### 4. Vérifier le statut

```bash
# Voir les conteneurs
docker compose ps

# Logs de l'application
docker compose logs -f app

# Logs de tous les services (app + base)
docker compose logs -f

# Logs PostgreSQL uniquement
docker compose logs -f db

# Redémarrer uniquement le service app (sans rebuild)
docker compose restart app

# Health check (Linux / macOS / Git Bash)
curl http://localhost:5000/health
```

### 5. Arrêter

```bash
docker compose down        # arrêt des conteneurs et du réseau
docker compose down -v     # idem + suppression du volume PostgreSQL (données effacées)
```

### Référence rapide — commandes Docker

| Action | Commande |
|--------|----------|
| Démarrer en arrière-plan | `docker compose up -d` |
| Rebuild + démarrer | `docker compose up -d --build` |
| Construire l’image sans démarrer | `docker compose build` |
| État des services | `docker compose ps` |
| Logs app | `docker compose logs -f app` |
| Redémarrer app | `docker compose restart app` |
| Arrêt | `docker compose down` |
| Arrêt + données DB | `docker compose down -v` |
| Health depuis le conteneur | `docker compose exec app python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:5000/health').read().decode())"` |
| Inspecter le réseau | `docker network inspect teunkal_net` |

---

## 🐳 Publier l'image Docker Hub (manuel)

Cette section est utile si vous devez montrer (pendant la présentation) que l’image Docker peut être construite et poussée vers Docker Hub.

1. Se connecter à Docker Hub

```bash
docker login -u lemiine
```

2. Construire l’image

```bash
docker build -t <votre_docker_hub_username>/teunkal:latest .
```

3. Pousser l’image

```bash
docker push <votre_docker_hub_username>/teunkal:latest
```

> Remarque : dans ce projet, l’image est aussi construite automatiquement via le CI/CD GitHub Actions (`.github/workflows/ci-cd.yml`).

---

## 🐳 Utilisation de l'image Docker Hub

L’image publiée par le CI/CD est du type `<votre_utilisateur_docker_hub>/teunkal:latest` (voir le secret `DOCKER_HUB_USERNAME` dans GitHub Actions).

```bash
docker pull <votre_utilisateur_docker_hub>/teunkal:latest
```

Pour lancer uniquement une image pré-tirée sans builder depuis les sources, il faudrait adapter la stack (par défaut ce dépôt utilise `docker compose` avec `build: .`).

---

## 📌 Publier le code sur GitHub (manuel)

Pour respecter l’exigence « dépôt GitHub public », vous pouvez pousser le projet avec ces commandes :

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<votre_utilisateur>/<votre_repo>.git
git push -u origin main
```

> Conseil : assurez-vous que le dépôt contient bien `Dockerfile`, `docker-compose.yml` (si utilisé) et `README.md`.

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

Pour vérifier facilement après un push : allez sur l’onglet `Actions` de GitHub (workflow `CI/CD`), puis après succès, faites un `docker pull` en local sur votre machine avec :

```bash
docker pull <votre_utilisateur_docker_hub>/teunkal:latest
```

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
