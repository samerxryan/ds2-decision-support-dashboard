# Campagne de tests fonctionnels (exécution réelle)

- Date : 2026-12-12
- Application : http://127.0.0.1:5000 (Flask + PostgreSQL local)
- Navigateur de capture : Microsoft Edge headless (captures réelles)
- Données : jeu de démonstration DS2 (`seed`)

| # | Fonctionnalité testée | Scénario de test | Résultat attendu | Résultat obtenu | Statut | Capture |
|---|---|---|---|---|---|---|
| 1 | Page de connexion | Ouvrir `/login` | Formulaire de connexion affiché | Page affichée avec champs email/mot de passe | PASS | `01-login-page.png` |
| 2 | Authentification invalide | Saisir un mauvais mot de passe | Message d'erreur, pas de session | Erreur affichée, reste sur login | PASS | `02-login-erreur.png` |
| 3 | Authentification valide (admin) | Se connecter avec `admin@ds2.demo` / `Demo1234!` | Accès au tableau de bord | Tableau de bord affiché | PASS | `03-dashboard-admin.png` |
| 4 | Tableau de bord global | Consulter KPI, alertes, portefeuille, triangle coûts/délais/qualité | Indicateurs et alertes cohérents affichés | KPI/alertes/projets affichés | PASS | `03-dashboard-admin.png` |
| 5 | Liste des projets | Ouvrir `/projects` | Liste des projets accessibles | Projets démo affichés | PASS | `04-projets-liste.png` |
| 6 | Création de projet (modal) | Ouvrir le formulaire "Nouveau projet" | Modal de création affichée | Modal affichée avec champs | PASS | `05-projet-creation-modal.png` |
| 7 | Création de projet (soumission) | Renseigner et soumettre un projet test | Projet créé et visible | Création exécutée (projet test ensuite supprimé du jeu démo) | PASS | `06-projet-cree.png` |
| 8 | Consultation projet - synthèse | Ouvrir le projet "Portail de suivi des demandes citoyennes" | Synthèse KPI/alertes affichée | Synthèse affichée | PASS | `07-projet-synthese.png` |
| 9 | Phases et tâches | Ouvrir l'onglet Phases et tâches | Phases/tâches listées | Structure affichée | PASS | `08-projet-taches.png` |
| 10 | Détail tâche (modal) | Ouvrir le détail d'une tâche | Détails, dépendances, affectations visibles | Modal détail affichée | PASS | `09-tache-detail-modal.png` |
| 11 | Gantt | Ouvrir l'onglet Gantt | Barres de planification/dependances affichées | Gantt affiché | PASS | `10-projet-gantt.png` |
| 12 | PERT / chemin critique | Ouvrir l'onglet Réseau PERT | Réseau, marges, chemin critique affichés | PERT affiché | PASS | `11-projet-pert.png` |
| 13 | Coûts & qualité | Ouvrir l'onglet Coûts et qualité | Tableau coûts/indicateurs qualité affiché | Vue coûts/qualité affichée | PASS | `12-projet-couts-qualite.png` |
| 14 | Ajout dépense (modal) | Ouvrir "Ajouter une dépense" | Formulaire de dépense affiché | Modal affichée | PASS | `13-cout-modal.png` |
| 15 | Risques & décisions | Ouvrir l'onglet Risques et décisions | Registre risques/décisions affiché | Vue affichée | PASS | `14-projet-risques-decisions.png` |
| 16 | Équipe | Ouvrir l'onglet Équipe | Membres du projet affichés | Liste membres affichée | PASS | `15-projet-equipe.png` |
| 17 | Journal | Ouvrir l'onglet Journal | Historique des actions affiché | Journal affiché | PASS | `16-projet-journal.png` |
| 18 | Administration utilisateurs | Ouvrir `/admin` | Liste utilisateurs affichée | Liste affichée | PASS | `17-admin-utilisateurs.png` |
| 19 | Création utilisateur (modal) | Ouvrir "Nouvel utilisateur" | Formulaire de création affiché | Modal affichée | PASS | `18-admin-nouvel-utilisateur.png` |
| 20 | Responsive mobile (dashboard) | Afficher dashboard en viewport mobile | Mise en page adaptée | Affichage mobile rendu | PASS | `19-mobile-dashboard.png` |
| 21 | Responsive mobile (projet) | Afficher projet en viewport mobile | Mise en page adaptée | Affichage mobile rendu | PASS | `20-mobile-projet.png` |
| 22 | Déconnexion | Déclencher la déconnexion | Retour à la page de connexion, session terminée | Redirection vers login | PASS | `21-apres-deconnexion.png` |
| 23 | API CRUD coûts (E2E) | Créer puis supprimer une dépense via UI/API (vérification antérieure) | Dépense créée puis supprimée, total restauré | Validé lors de la vérification navigateur précédente | PASS | `12-projet-couts-qualite.png` |

## Tests automatisés complémentaires

- Pytest : **89 passés, 0 échec** (voir `test-results.md` / `test-results-raw.txt`).
- Les tests automatisés couvrent aussi les cas invalides (validation), permissions/IDOR, CSRF, règles métier et calculs (PERT, métriques).