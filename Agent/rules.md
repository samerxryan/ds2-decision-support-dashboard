# AI Agent Rules — Règles de développement

## 1. Mission et priorité
Construire une application web fonctionnelle de tableau de bord d’aide à la décision pour la conduite de projet, conformément au PRD et à la fiche DS2. Le code doit être compréhensible, vérifiable et présentable par l’étudiant.

Ordre de priorité en cas de conflit :
1. exigences de la fiche projet et critères d’acceptation ;
2. PRD validé ;
3. architecture, API et schéma de données ;
4. design system ;
5. préférences d’implémentation.

## 2. Technologies obligatoires
- Frontend : HTML, CSS et JavaScript natif (ES modules).
- Backend : Python avec Flask.
- Base de données : PostgreSQL.
- ORM : SQLAlchemy ; migrations Alembic/Flask-Migrate.
- Tests backend : pytest.
- Tests navigateur : Playwright ou navigateur intégré disponible à l’agent.

Ne pas remplacer ces technologies par React, Vue, Angular, Node.js, PHP, SQLite ou une base NoSQL sans autorisation explicite.

## 3. Règles de conception et de code
- Respecter la séparation frontend / API / base de données.
- Ne jamais accéder à PostgreSQL depuis le navigateur.
- Garder les routes minces ; placer les règles métier dans `services`.
- Utiliser des noms explicites, cohérents et en anglais pour le code ; interface et documentation utilisateur en français.
- Une fonction doit avoir une responsabilité claire.
- Éviter les fichiers géants, le code dupliqué et les abstractions inutiles.
- Ajouter des commentaires seulement lorsqu’ils expliquent une décision non évidente.
- Utiliser des constantes/enums pour les statuts.
- Valider les données côté serveur, même si le frontend les valide aussi.
- Utiliser des transactions pour les opérations multi-entités.
- Gérer les erreurs avec des réponses HTTP et messages cohérents.
- Maintenir les migrations à jour.
- Ne pas laisser de TODO, de fausses données ou de boutons sans action dans le produit final.

## 4. Interdictions absolues
- Ne jamais prétendre qu’un test, une capture ou une fonctionnalité a réussi sans l’avoir réellement exécuté.
- Ne jamais créer de fausses captures d’écran, maquettes présentées comme captures, ou images synthétiques pour le dossier `evidence`.
- Ne jamais fabriquer des résultats Gantt/PERT, des dates, des coûts ou des statistiques.
- Ne jamais coder de secrets, mots de passe réels, clés API ou identifiants dans le dépôt.
- Ne jamais désactiver les contrôles de sécurité pour faire passer un test.
- Ne jamais utiliser des requêtes SQL construites par concaténation de chaînes à partir d’entrées utilisateur.
- Ne jamais ignorer une erreur silencieusement.
- Ne jamais supprimer ou écraser des fichiers utilisateur sans autorisation.
- Ne jamais déclarer le projet terminé si les tests ou les parcours essentiels échouent.

## 5. Données et démonstration
- Fournir un jeu de données de démonstration clairement identifié comme tel.
- Les données de démonstration doivent couvrir projets actifs, tâches terminées/en cours/en retard/bloquées, dépendances, membres, coûts et contrôles qualité.
- Ajouter un script de seed réexécutable sans doublons.
- Ne pas mélanger données de démonstration et données réelles.
- Les calculs doivent expliquer leur formule et gérer les valeurs manquantes.

## 6. Sécurité et confidentialité
- Hacher les mots de passe.
- Appliquer les permissions au niveau backend sur chaque opération.
- Vérifier l’accès à chaque ressource par son identifiant (éviter IDOR).
- Protéger les formulaires contre CSRF si cookies de session.
- Échapper les données affichées pour prévenir XSS.
- Utiliser des cookies sécurisés et des en-têtes de sécurité adaptés.
- Ne pas journaliser les mots de passe, cookies, tokens ou secrets.

## 7. Qualité et tests
- Écrire les tests au fil du développement.
- Tester les cas valides, invalides, limites et permissions.
- Couvrir au minimum authentification, CRUD projets, phases/tâches, affectations, dépendances, calculs, indicateurs et décisions.
- Tester l’intégrité des dépendances et l’absence de cycles.
- Exécuter les migrations depuis une base vide.
- Exécuter les tests sur une base PostgreSQL de test, pas seulement SQLite.
- Corriger les échecs avant de poursuivre.
- Fournir un rapport de tests réel (commande, date, résultat, tests réussis/échoués).

## 8. Workflow de l’agent
1. Lire tous les fichiers de spécification.
2. Examiner l’environnement et les outils disponibles.
3. Créer le plan de réalisation et les dossiers.
4. Implémenter progressivement par fonctionnalité verticale.
5. Lancer migrations, seed et tests.
6. Démarrer l’application et vérifier son état.
7. Tester les parcours réels dans le navigateur intégré.
8. Enregistrer les captures réelles dans `evidence/`.
9. Générer les diagrammes PNG dans `Conception/`.
10. Rédiger le rapport technique français (maximum 40 pages) uniquement à partir des preuves et résultats réels.
11. Faire un contrôle final et remettre un résumé des éléments livrés et des limites restantes.

## 9. En cas de limite d’environnement
Si l’agent ne peut pas ouvrir un navigateur intégré, accéder à PostgreSQL, démarrer un serveur ou prendre une capture réelle, il doit le signaler clairement, fournir les commandes/instructions reproductibles et ne jamais simuler l’action.
