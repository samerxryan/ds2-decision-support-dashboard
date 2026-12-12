# API Specification — REST/JSON

## 1. Conventions
- Préfixe : `/api/v1`
- Format : JSON UTF-8.
- Dates : ISO 8601 (`YYYY-MM-DD` ou date-heure avec fuseau).
- Identifiants : UUID.
- Authentification recommandée : session sécurisée par cookie ; endpoints de connexion/déconnexion dédiés.
- Réponses d’erreur cohérentes :

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Certaines données sont invalides.",
    "details": {"name": "Ce champ est obligatoire."}
  }
}
```

Codes usuels : `200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, `422`, `500`.

## 2. Authentification
| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/auth/login` | Authentifier `{email, password}` |
| POST | `/auth/logout` | Fermer la session |
| GET | `/auth/me` | Retourner l’utilisateur courant et ses rôles |

## 3. Utilisateurs et équipe
| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/users` | Liste paginée (admin/chef autorisé) |
| POST | `/users` | Créer un utilisateur |
| GET | `/users/{user_id}` | Détail |
| PATCH | `/users/{user_id}` | Modifier les informations |
| PATCH | `/users/{user_id}/status` | Activer/désactiver |

## 4. Projets
| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/projects` | Projets accessibles |
| POST | `/projects` | Créer un projet |
| GET | `/projects/{project_id}` | Détail |
| PATCH | `/projects/{project_id}` | Modifier |
| DELETE | `/projects/{project_id}` | Archiver/supprimer selon politique définie |

Exemple de création :
```json
{
  "name": "Déploiement du portail",
  "description": "Projet de démonstration",
  "objective": "Livrer un portail fiable",
  "start_date": "2026-12-01",
  "end_date": "2027-01-15",
  "budget": 12000,
  "methodology": "hybrid"
}
```

## 5. Phases, étapes et tâches
| Méthode | Endpoint | Description |
|---|---|---|
| GET/POST | `/projects/{project_id}/phases` | Lister/créer phases |
| PATCH/DELETE | `/phases/{phase_id}` | Modifier/retirer phase |
| GET/POST | `/phases/{phase_id}/tasks` | Lister/créer tâches |
| GET | `/tasks/{task_id}` | Détail |
| PATCH | `/tasks/{task_id}` | Modifier tâche |
| DELETE | `/tasks/{task_id}` | Supprimer si non référencée |
| PATCH | `/tasks/{task_id}/progress` | Mettre à jour avancement/statut |

Une tâche peut contenir : titre, description, dates prévues, durée estimée, dates réelles, coût prévu/réel, progression, statut, priorité, responsable et livrable.

## 6. Dépendances et affectations
| Méthode | Endpoint | Description |
|---|---|---|
| GET/POST | `/tasks/{task_id}/dependencies` | Lire/ajouter prédécesseurs |
| DELETE | `/tasks/{task_id}/dependencies/{dependency_id}` | Retirer dépendance |
| GET/POST | `/tasks/{task_id}/assignments` | Lister/affecter membres |
| DELETE | `/tasks/{task_id}/assignments/{assignment_id}` | Retirer affectation |

Le serveur doit refuser les dépendances cycliques et les références à une tâche d’un autre projet.

## 7. Suivi, qualité, risques et décisions
| Méthode | Endpoint | Description |
|---|---|---|
| GET/POST | `/projects/{project_id}/costs` | Enregistrer des coûts |
| GET/POST | `/projects/{project_id}/quality-checks` | Contrôles qualité |
| GET/POST | `/projects/{project_id}/risks` | Risques et mesures |
| GET/POST | `/projects/{project_id}/decisions` | Décisions du décideur |
| PATCH | `/decisions/{decision_id}` | Modifier le suivi d’une décision |

## 8. Planification et tableau de bord
| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/projects/{project_id}/dashboard` | KPIs et alertes |
| GET | `/projects/{project_id}/schedule/gantt` | Données de diagramme Gantt |
| GET | `/projects/{project_id}/schedule/pert` | Réseau PERT, marges et chemin critique |
| GET | `/projects/{project_id}/report-summary` | Synthèse pour export/rapport |

Les résultats de calcul doivent inclure la date de calcul, les hypothèses, les tâches non planifiables et la formule des indicateurs.

## 9. Pagination et filtres
Listes : `?page=1&per_page=20&status=in_progress&assignee_id=...`. Réponse :
```json
{
  "data": [],
  "meta": {"page": 1, "per_page": 20, "total": 0}
}
```

## 10. Autorisations minimales
- Administrateur : gestion des utilisateurs et accès global.
- Chef de projet : gestion des projets dont il est responsable ou membre autorisé.
- Membre : lecture du projet autorisé et mise à jour des tâches qui lui sont affectées.
- Lecteur/MOA : lecture seule des projets explicitement partagés.

Les permissions doivent être vérifiées côté serveur sur chaque endpoint, pas uniquement dans l’interface.
