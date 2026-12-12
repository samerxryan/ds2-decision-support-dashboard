# Architecture

## Vue d'ensemble

- **Frontend** (`frontend/`) : pages HTML servies par Flask, styles `assets/css/app.css`, logique ES modules (`api.js`, `layout.js`, vues par page). Le navigateur appelle l'API JSON avec cookie de session + jeton CSRF.
- **Backend** (`backend/app/`) : factory Flask (`create_app`), Blueprint API v1 (`/api/v1`), modèles SQLAlchemy, services métier, routes par domaine.
- **Base PostgreSQL** : tables utilisateurs/rôles, projets/membres/phases/tâches, dépendances, affectations, coûts, contrôles qualité, risques, décisions, journal d'audit.

## Modules backend

- `routes/auth.py` : login/logout/me/csrf.
- `routes/projects.py` : CRUD projets, membres, activité.
- `routes/tasks.py` : phases, tâches, dépendances, affectations.
- `routes/tracking.py` : coûts, qualité, risques, décisions.
- `routes/dashboard.py` : dashboard global/projet, Gantt, PERT, rapport de synthèse, enums.
- `routes/users.py` : administration des comptes.
- `services/permissions.py` : contrôle d'accès serveur (admin/manager/contributor/viewer, appartenance projet, affectation).
- `services/schedule_service.py` : calcul CPM/PERT (FS/SS/FF/SF, lag, cycle, marges, chemin critique, Gantt).
- `services/metrics_service.py` : KPI, alertes, formules, sources.
- `services/audit_service.py` : journalisation.

## Sécurité

- Sessions Flask (cookie HttpOnly, SameSite Lax).
- CSRF sur requêtes mutantes (`X-CSRF-Token`, jeton en session).
- Contrôle d'accès serveur sur chaque ressource projet.
- Mots de passe hachés.
- En-têtes de sécurité (CSP, X-Frame-Options, nosniff, etc.).

## Données

Migration initiale : `backend/migrations/versions/07e3a106a4ea_initial_schema.py`.
Le seed de démonstration est idempotent/ré-exécutable (`flask --app run.py seed`).
