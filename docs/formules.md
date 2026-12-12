# Formules et règles de calcul

## Avancement

- Formule : `Somme(avancement_i × poids_i) / Somme(poids_i)`.
- Poids : durée estimée de la tâche en jours ; à défaut `1`.
- Une valeur inconnue (aucune tâche) est renvoyée comme `null` / « non renseigné ».

## Retards

- Tâche en retard : tâche non terminée (`status != done`) dont `planned_end < date du jour`.

## Budget

- Coût prévu : somme des `planned_cost` des tâches renseignés.
- Coût réel : somme des `cost_entries.amount` du projet ; à défaut somme des `actual_cost` des tâches.
- Écart : `coût réel cumulé - coût prévu cumulé`.
- Consommation : `coût réel cumulé / budget projet × 100` (si budget > 0).

## Qualité

- Taux de réussite : `contrôles réussis / (réussis + échoués) × 100`.
- Les contrôles `pending` sont exclus du taux.

## Risques

- Criticité : `probabilité × impact` (échelle 1..5). Alerte forte si risque ouvert avec criticité >= 15.

## PERT / CPM

- Durées en jours calendaires (`estimated_duration_days`).
- Dépendances : FS, SS, FF, SF avec décalage (`lag_days`, signé).
- Détection de cycle : calcul refusé/invalidé en présence de cycle.
- Calcul : passe avant (ES/EF), passe arrière (LS/LF), marge totale `LS-ES`, chemin critique = marge nulle.
- Tâches sans durée : exclues du calcul et signalées (`computable=false` si des durées manquent).
- Ancrage calendrier : `project.start_date`, sinon première `planned_start`, sinon dates relatives sans ancrage.

## Gantt

- Les dates planifiées saisies sont prioritaires.
- À défaut, dates dérivées de l'ancrage et du calcul CPM.
- Les dépendances et la criticité CPM sont affichées.
