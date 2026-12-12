# PRD — Tableau de bord d’aide à la décision pour la conduite de projet

## 1. Contexte et source
Ce document formalise le projet demandé dans la **Fiche Projet DS2 – Conduite de projet** (2 pages). La fiche concerne le module *Méthodologie de Conduite de projet*, niveau 3ème année, semestre S1, pour les parcours ING_TWI, ING_CCDS et ING_DSAI. Le projet peut être individuel ou en groupe de trois étudiants maximum, sur une durée annoncée de deux semaines. Le livrable attendu est une application : conception et développement d’un tableau de bord aidant le décideur à prendre des décisions.

La fiche décrit l’objectif comme la structuration des objectifs, l’organisation des équipes et le suivi séquentiel des étapes, dans le respect du triangle d’or : **coûts, délais et qualité**. Elle demande également de présenter le problème et la solution, la méthodologie choisie, les diagrammes Gantt et PERT, leur comparaison et le tableau de bord avec les décisions à prendre à chaque étape.

> Périmètre documentaire : la fiche ne fournit pas de liste détaillée d’écrans, de règles métier, de rôles applicatifs, de champs de données ni de règles de calcul. Les fonctionnalités ci-dessous constituent donc une proposition cohérente à valider avec l’enseignant/MOA, et non des exigences textuellement imposées par la fiche.

## 2. Vision du produit
Créer une application web centralisée permettant à un responsable de projet de planifier un projet, organiser ses tâches et ressources, suivre l’avancement, surveiller coûts/délais/qualité et disposer d’indicateurs fiables pour décider des actions correctives.

## 3. Objectifs
- Structurer les objectifs, phases, étapes et tâches d’un projet.
- Définir les dépendances entre tâches et visualiser le calendrier.
- Identifier les acteurs, responsables et ressources humaines.
- Suivre les dates prévues/réelles, les coûts prévus/réels et les indicateurs de qualité.
- Donner une vue synthétique au décideur et attirer son attention sur les écarts et risques.
- Conserver un historique des changements importants et des décisions.
- Fournir une application testable, documentée et présentable.

## 4. Acteurs proposés
- **Administrateur** : gère les comptes, rôles et paramètres de référence.
- **Chef de projet / Décideur** : crée et pilote les projets, affecte les ressources, consulte les indicateurs, valide les décisions.
- **Membre d’équipe** : consulte ses tâches, met à jour leur avancement et signale les blocages.
- **Lecteur / MOA** : consulte les informations et rapports sans modifier les données.

Ces rôles sont une proposition fonctionnelle ; la fiche source évoque la MOA, le décideur, les acteurs et responsabilités, sans définir une matrice de permissions applicative.

## 5. Périmètre fonctionnel proposé

### 5.1 Authentification et accès
- Connexion et déconnexion.
- Gestion des rôles et autorisations.
- Accès aux projets selon les droits attribués.

### 5.2 Gestion des projets
- Créer, consulter, modifier et archiver un projet.
- Définir nom, description, objectifs, dates, budget, statut et responsable.
- Définir une méthodologie (par exemple séquentielle/classique ou agile) et la décrire.
- Définir les critères de réussite et de qualité.

### 5.3 Phases, étapes et tâches
- Organiser un projet en phases, étapes et tâches.
- Définir pour chaque étape : entrées, activités, acteurs/responsabilités et sorties/livrables, conformément à la fiche.
- Définir priorité, durée estimée, dates, coût estimé, statut et responsable.
- Définir des dépendances entre tâches et empêcher les dépendances circulaires.
- Mettre à jour l’avancement et documenter les blocages.

### 5.4 Équipe et ressources
- Gérer les membres et leurs compétences (données minimales).
- Affecter un ou plusieurs membres à une tâche.
- Visualiser la charge et les responsabilités.
- Éviter les affectations à des utilisateurs inactifs.

### 5.5 Planning Gantt et réseau PERT
- Générer une vue Gantt à partir des dates, durées et dépendances.
- Générer un réseau PERT à partir des dépendances.
- Calculer, lorsque les données le permettent, les dates au plus tôt/au plus tard, marges et chemin critique.
- Signaler les données insuffisantes plutôt que fabriquer des résultats.
- Permettre une comparaison Gantt/PERT dans le tableau de bord et dans le rapport.

### 5.6 Suivi et aide à la décision
- Afficher l’avancement global et par tâche.
- Comparer coûts prévus et réels.
- Comparer dates prévues et réelles et identifier les retards.
- Suivre des contrôles qualité simples (critères, résultat, date, responsable).
- Afficher risques, blocages, alertes et décisions.
- Enregistrer une décision avec contexte, responsable, date, justification et action associée.

### 5.7 Tableau de bord et rapports
- Vue synthétique par projet : avancement, échéances proches/en retard, budget consommé, tâches bloquées, indicateurs qualité.
- Filtres par projet, statut, responsable et période.
- Export des données et synthèse en CSV/PDF si réalisable.
- Les indicateurs doivent afficher leur formule ou une info-bulle explicative.

## 6. Exigences fonctionnelles (résumé)
| ID | Exigence |
|---|---|
| FR-01 | Un utilisateur autorisé peut se connecter et se déconnecter. |
| FR-02 | Un chef de projet peut créer et gérer un projet. |
| FR-03 | Un projet peut être décomposé en phases, étapes et tâches. |
| FR-04 | Chaque étape documente entrées, activités, acteurs/responsabilités et sorties. |
| FR-05 | Les tâches peuvent être affectées à des membres de l’équipe. |
| FR-06 | Les tâches peuvent dépendre d’autres tâches. |
| FR-07 | L’avancement, les coûts, les dates et les contrôles qualité peuvent être suivis. |
| FR-08 | L’application présente une planification Gantt. |
| FR-09 | L’application présente un réseau PERT et le chemin critique lorsque calculable. |
| FR-10 | Le tableau de bord présente les indicateurs utiles à la décision. |
| FR-11 | Le décideur peut enregistrer une décision et son action de suivi. |
| FR-12 | Les utilisateurs disposent uniquement des actions permises par leur rôle. |

## 7. Exigences non fonctionnelles
- **Sécurité** : mots de passe hachés, contrôle d’accès côté serveur, validation des entrées, protection CSRF pour les sessions, requêtes SQL paramétrées, secrets hors du dépôt.
- **Confidentialité** : les données d’un projet ne sont visibles qu’aux utilisateurs autorisés.
- **Fiabilité** : contraintes d’intégrité en base et transactions pour les opérations cohérentes.
- **Performance** : chargement fluide des vues usuelles sur un jeu de données de démonstration réaliste.
- **Ergonomie** : interface responsive, cohérente, accessible au clavier et compréhensible.
- **Maintenabilité** : séparation frontend/backend, code modulaire, conventions explicites et tests automatisés.
- **Traçabilité** : journaliser les événements métier importants sans enregistrer de secrets.
- **Compatibilité** : navigateurs modernes récents.

## 8. Indicateurs de pilotage proposés
- Avancement global = moyenne pondérée de l’avancement des tâches (pondération par durée estimée, formule affichée).
- Tâches en retard = tâches non terminées dont la date de fin prévue est antérieure à la date du jour.
- Écart budgétaire = coût réel cumulé − coût prévu cumulé.
- Taux de consommation budgétaire = coût réel cumulé / budget total × 100.
- Tâches bloquées = nombre de tâches au statut « bloquée ».
- Qualité = contrôles réussis / contrôles réalisés × 100.

Les valeurs inconnues doivent être indiquées « non renseigné » et non remplacées par zéro sans justification.

## 9. Hors périmètre initial
- Comptabilité/facturation complète.
- Paie et gestion RH avancée.
- Application mobile native.
- Intégrations externes (ERP, messagerie, calendrier) sans validation.
- Prédictions basées sur IA ou décisions automatiques non explicables.

## 10. Critères d’acceptation
- Un utilisateur peut se connecter et accéder aux fonctionnalités autorisées.
- Un chef de projet peut créer un projet, ses phases/étapes/tâches et les affectations.
- Les entrées, activités, responsabilités et sorties d’une étape sont enregistrables et consultables.
- Les dépendances sont validées et ne peuvent pas former de cycle.
- Les vues Gantt et PERT reflètent les données réelles du projet.
- Les indicateurs du tableau de bord correspondent aux données persistées et leurs formules sont documentées.
- Les actions principales sont couvertes par des tests automatisés et des tests navigateur.
- Les captures de preuve montrent l’application réellement exécutée et les parcours testés.

## 11. Hypothèses à confirmer
1. Les rôles exacts et leur niveau d’accès.
2. La méthodologie à utiliser ou à présenter.
3. Les règles de calcul des coûts, de l’avancement et de la qualité.
4. La nécessité d’un export PDF/CSV.
5. La portée de la gestion multi-projets et multi-équipes.
