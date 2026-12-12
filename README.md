# DS2 — Tableau de bord de conduite de projet

Application web de pilotage de projets (DS2) : portefeuille, phases/tâches, dépendances, Gantt, réseau PERT/chemin critique, coûts, qualité, risques, décisions et indicateurs d'aide à la décision.

## Pile technique

- Frontend : HTML, CSS, JavaScript ES modules (sans framework), Chart.js local.
- Backend : Python / Flask (Blueprint `/api/v1`), SQLAlchemy, Flask-Migrate/Alembic.
- Base de données : PostgreSQL.
- Tests : pytest (API/intégration) + vérifications navigateur manuelles.

## Structure

- `frontend/` : pages et assets (`/login`, `/dashboard`, `/projects`, `/project`, `/admin`).
- `backend/` : application Flask, modèles, services, routes, migrations.
- `tests/` : suite pytest.
- `scripts/` : scripts utilitaires (export rapport).
- `evidence/` : preuves (capture login, résultats tests).
- `Conception/` : diagrammes PlantUML (PNG + sources `.puml`).
- `docs/` : notes d'architecture, formules et installation.
- `Agent/` : cahier des charges / spécifications de référence.

## Prérequis

- Python 3.11+ (validé avec Python 3.14)
- PostgreSQL 14+ (validé avec PostgreSQL 19)
- Node.js optionnel (non requis à l'exécution)

## Installation

```powershell
cd C:\Users\samer\Desktop\DicesionDashboard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

Configurer `.env` avec les URL PostgreSQL réelles (`ds2` et `ds2_test`) et une `SECRET_KEY`.

## Base de données

Créer les bases `ds2` et `ds2_test` sur votre instance PostgreSQL, puis appliquer les migrations :

```powershell
cd backend
$env:FLASK_APP="run.py"
python -m flask --app run.py db upgrade
python -m flask --app run.py seed
```

La commande `seed` est ré-exécutable : elle remet en place le jeu de démonstration (comptes, projets, tâches, dépendances, coûts, qualité, risques, décisions, journal).

## Lancement

```powershell
cd backend
python -m flask --app run.py run --port 5000
```

Application : http://127.0.0.1:5000

## Comptes de démonstration

Mot de passe commun : `Demo1234!`

| Rôle | Email |
|---|---|
| Administrateur | admin@ds2.demo |
| Chef de projet | chef@ds2.demo |
| Membre d'équipe | membre@ds2.demo |
| Membre d'équipe | membre2@ds2.demo |
| Lecteur / MOA | moa@ds2.demo |

## Tests

```powershell
cd C:\Users\samer\Desktop\DicesionDashboard
python -m pytest tests -v
```

Les tests utilisent `TEST_DATABASE_URL` (base `ds2_test`), recréent le schéma via Alembic au démarrage de session puis isolent les données par test.

## Limites / hypothèses

- Le calcul PERT/CPM utilise des durées en jours calendaires et un ancrage sur la date de début projet (sinon la plus ancienne date planifiée). Les tâches sans durée estimée sont exclues du calcul et signalées.
- Les coûts réels agrègent les dépenses saisies (`cost_entries`) ; à défaut, les coûts réels des tâches sont utilisés comme repli.
- Les captures authentifiées complètes dépendent de la visibilité de la fenêtre du navigateur de bureau ; la capture de connexion réelle et les résultats pytest sont fournis dans `evidence/`.
