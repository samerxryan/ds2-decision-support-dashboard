# Résultats des tests automatisés

- Date d'exécution : 2026-12-12
- Environnement : Windows, Python 3.14, PostgreSQL 19 local (127.0.0.1:5433), base ds2_test
- Commande : python -m pytest tests -v
- Résultat : **89 tests passés, 0 échec, 3 avertissements** (46-49 s)

## Couverture fonctionnelle vérifiée

- Authentification : connexion, session /auth/me, CSRF, déconnexion, compte désactivé.
- Projets : CRUD, validation, archivage/restauration, recherche/filtres, membres.
- Permissions / IDOR : accès anonyme refusé, cloisonnement inter-projets, rôles admin/manager/contributor/viewer, affectation requise pour mise à jour d'avancement.
- Phases / tâches / dépendances / affectations : validations, règles de statut/avancement, dépendances FS/SS/FF/SF, détection de cycle, contraintes d'affectation.
- Planification : calcul CPM/PERT, chemin critique, marge, décalage (lag), tâches sans durée exclues, Gantt dérivé.
- Indicateurs : avancement pondéré, retards, budget/écarts, qualité (en attente exclue), risques, décisions, alertes, synthèse globale/rapport.
- Suivi : coûts, contrôles qualité, risques, décisions, journal d'activité.
- Utilisateurs : création/liste/profil/rôles/activation-désactivation, protections admin.
- Migrations : révision Alembic en tête, tables/contraintes/index clés présents.

## Avertissements observés (non bloquants)

- PytestRemovedIn10Warning provenant de nyio/pytest_plugin.py (dépendance hors code projet).
- DeprecationWarning Flask-SQLAlchemy get_engine() provenant du gabarit ackend/migrations/env.py (Alembic/Flask-Migrate).

## Preuve brute

La sortie complète pytest -v est enregistrée dans evidence/test-results-raw.txt.
