# Baladiya-Trust : backend (Étudiant 1)

## Installation

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Base de données PostgreSQL

```
docker compose up -d
set POSTGRES_HOST=localhost
python manage.py migrate
```

Sans `POSTGRES_HOST`, le projet utilise SQLite (utile pour les tests locaux).

## Lancer les tests

```
python manage.py test core
```

## Lancer le serveur

```
python manage.py runserver
```

## Routes principales

| Méthode | Route | Rôle requis |
|---|---|---|
| POST | /api/auth/register/ | public |
| POST | /api/auth/login/ | public |
| POST | /api/auth/refresh/ | public |
| GET | /api/v1/municipalities/ | connecté |
| POST | /api/v1/municipalities/ | NATIONAL_ADMIN |
| POST | /api/v1/proposals/ | COOP_MEMBER |
| PATCH | /api/v1/proposals/{id}/ | REGIONAL_AUDITOR ou NATIONAL_ADMIN |
| POST | /api/v1/votes/ | COOP_MEMBER |
| POST | /api/v1/projects/ | REGIONAL_AUDITOR ou NATIONAL_ADMIN |

Les diagrammes UML sont dans `docs/UML.md`.
