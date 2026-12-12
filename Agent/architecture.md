# Architecture — Tableau de bord de conduite de projet

## 1. Vue d’ensemble
Architecture web en trois couches :
1. **Frontend** : HTML5, CSS3 et JavaScript natif. Il affiche les pages, valide les formulaires côté client à titre d’assistance et communique avec l’API REST.
2. **Backend** : Python avec Flask (choix recommandé pour une API REST légère et explicite). Il porte les règles métier, l’authentification, les autorisations, les validations et les calculs Gantt/PERT/indicateurs.
3. **Base de données** : PostgreSQL. Elle conserve utilisateurs, projets, tâches, dépendances, affectations, coûts, contrôles qualité, décisions et journaux.

Le navigateur ne se connecte jamais directement à PostgreSQL. Toutes les opérations passent par le backend.

## 2. Schéma logique

```mermaid
flowchart LR
    U[Utilisateur] --> B[Navigateur web]
    B --> FE[Frontend HTML / CSS / JavaScript]
    FE -->|HTTPS / JSON| API[API REST Python / Flask]
    API --> AUTH[Authentification et autorisations]
    API --> SVC[Services métier]
    SVC --> DB[(PostgreSQL)]
    SVC --> CALC[Calculs indicateurs / Gantt / PERT]
    CALC --> SVC
    API --> LOG[Journal d'audit]
```

## 3. Organisation du backend
Structure suggérée :

```text
backend/
  app/
    __init__.py
    config.py
    extensions.py
    models/
    schemas/
    routes/
      auth.py
      users.py
      projects.py
      phases.py
      tasks.py
      resources.py
      dependencies.py
      dashboard.py
      decisions.py
      quality.py
    services/
      project_service.py
      schedule_service.py
      pert_service.py
      metrics_service.py
      permission_service.py
    utils/
      security.py
      validators.py
      errors.py
  migrations/
  tests/
  run.py
```

- `routes` : contrôleurs HTTP, sans logique métier complexe.
- `services` : règles métier et calculs.
- `models` : entités SQLAlchemy.
- `schemas` : validation et sérialisation des entrées/sorties.
- `migrations` : évolution contrôlée du schéma PostgreSQL.
- `tests` : tests unitaires, intégration et API.

## 4. Organisation du frontend
```text
frontend/
  index.html
  login.html
  dashboard.html
  projects/
  tasks/
  team/
  planning/
  decisions/
  assets/
    css/
    js/
    icons/
```
Utiliser des modules JavaScript par domaine (`api.js`, `auth.js`, `dashboard.js`, `projects.js`, etc.). Centraliser les appels HTTP et la gestion des erreurs. Ne pas dupliquer les styles.

## 5. Flux de données
1. L’utilisateur effectue une action dans le navigateur.
2. JavaScript envoie une requête HTTP à l’API avec JSON.
3. Flask authentifie l’utilisateur et vérifie ses permissions.
4. Le schéma valide les données.
5. Le service métier applique les règles et ouvre une transaction si nécessaire.
6. SQLAlchemy exécute des requêtes paramétrées vers PostgreSQL.
7. L’API retourne un code HTTP cohérent et une réponse JSON.
8. Le frontend met à jour la vue et affiche un retour accessible.

## 6. Technologies proposées
| Couche | Technologie | Rôle |
|---|---|---|
| Frontend | HTML5 | Structure sémantique |
| Frontend | CSS3 | Mise en page responsive et design system |
| Frontend | JavaScript ES modules | Interactions et appels API |
| Backend | Python 3 | Langage serveur |
| Backend | Flask | API REST |
| ORM | SQLAlchemy | Accès aux données |
| Migrations | Alembic / Flask-Migrate | Versionnement du schéma |
| Validation | Marshmallow ou Pydantic | Validation/sérialisation |
| Base de données | PostgreSQL | Persistance relationnelle |
| Tests | pytest | Tests backend/API |
| Navigateur | Playwright | Tests end-to-end et captures |
| Déploiement local | Docker Compose (optionnel) | Environnement reproductible |

La fiche projet ne prescrit pas de langage ni de framework : ces choix répondent à la demande technique du commanditaire du projet.

## 7. Sécurité
- Authentification par session sécurisée (cookie HttpOnly, Secure en HTTPS, SameSite) ou jeton si une architecture séparée le justifie. Préférer une session pour une application web classique.
- Hachage des mots de passe avec Argon2id ou Werkzeug scrypt.
- Vérification des rôles et de l’appartenance au projet sur chaque endpoint protégé.
- Protection CSRF si authentification par cookie.
- Validation serveur systématique et requêtes ORM/paramétrées.
- CORS limité aux origines nécessaires.
- Variables sensibles dans `.env` non versionné.
- Messages d’erreur sans trace technique ni données confidentielles.

## 8. Déploiement et configuration
En développement : frontend servi statiquement, API Flask et PostgreSQL locaux. En production/démonstration : serveur WSGI (Gunicorn) derrière un reverse proxy HTTPS ; PostgreSQL non exposé publiquement. Prévoir migrations et sauvegarde de la base.

## 9. Décisions d’architecture
- Monolithe modulaire plutôt que microservices : périmètre académique limité et durée de deux semaines.
- API REST JSON : séparation claire de l’interface et des règles métier.
- PostgreSQL : relations, contraintes et transactions adaptées aux dépendances entre tâches.
- Calcul Gantt/PERT côté serveur : résultats cohérents et testables.
