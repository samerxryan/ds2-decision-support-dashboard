# Preuves de vérification

## Captures réelles (navigateur, application en exécution)

Captures prises le 2026-12-12 via Microsoft Edge headless (CDP) sur l'application DS2 réelle en exécution (`http://127.0.0.1:5000`) :

- `01-login-page.png` — page de connexion.
- `02-login-erreur.png` — authentification invalide (message d'erreur).
- `03-dashboard-admin.png` — tableau de bord administrateur.
- `04-projets-liste.png` — liste des projets.
- `05-projet-creation-modal.png` — modal de création de projet.
- `06-projet-cree.png` — résultat après soumission création projet.
- `07-projet-synthese.png` — synthèse projet.
- `08-projet-taches.png` — onglet phases et tâches.
- `09-tache-detail-modal.png` — détail d'une tâche.
- `10-projet-gantt.png` — vue Gantt.
- `11-projet-pert.png` — vue PERT / chemin critique.
- `12-projet-couts-qualite.png` — coûts et qualité.
- `13-cout-modal.png` — modal ajout de dépense.
- `14-projet-risques-decisions.png` — risques et décisions.
- `15-projet-equipe.png` — équipe.
- `16-projet-journal.png` — journal d'activité.
- `17-admin-utilisateurs.png` — administration utilisateurs.
- `18-admin-nouvel-utilisateur.png` — modal nouvel utilisateur.
- `19-mobile-dashboard.png` — dashboard mobile.
- `20-mobile-projet.png` — projet mobile.
- `21-apres-deconnexion.png` — retour login après déconnexion.

## Tests

- `test-fonctionnels.md` — tableau de suivi des tests fonctionnels.
- `test-results.md` — synthèse pytest.
- `test-results-raw.txt` — sortie complète `pytest -v` (89 passés, 0 échec).

## Note

Les captures authentifiées ont été obtenues par automatisation CDP sur Edge headless connecté à l'application locale réelle (pas de maquettes). Le jeu de démonstration seed a été utilisé. Le projet de test créé pendant la capture a été supprimé après la campagne.