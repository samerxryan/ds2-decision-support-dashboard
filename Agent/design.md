# Design System — Direction UI/UX

## 1. Intention visuelle
Créer une interface de gestion professionnelle, sobre et humaine, inspirée des outils modernes de pilotage et d’analyse. L’interface doit évoquer la clarté, la maîtrise et la prise de décision. Éviter l’apparence de template générique généré automatiquement, les dégradés décoratifs excessifs, les emojis comme icônes et les animations inutiles.

## 2. Palette
| Token | Couleur | Usage |
|---|---|---|
| `--color-primary-900` | `#16324F` | Navigation, titres forts |
| `--color-primary-700` | `#24557A` | Actions principales |
| `--color-primary-100` | `#EAF1F6` | Surfaces bleutées |
| `--color-accent` | `#0F8B8D` | Accent, progression |
| `--color-bg` | `#F5F7FA` | Fond global |
| `--color-surface` | `#FFFFFF` | Cartes et panneaux |
| `--color-text` | `#17212B` | Texte principal |
| `--color-muted` | `#64748B` | Texte secondaire |
| `--color-border` | `#DCE3EA` | Bordures |
| `--color-success` | `#23845B` | Succès |
| `--color-warning` | `#B7791F` | Attention |
| `--color-danger` | `#C2413A` | Erreur/retard |
| `--color-info` | `#3577A8` | Information |

Les couleurs d’état doivent toujours être accompagnées d’un libellé ou d’une icône, jamais indiquées par la couleur seule.

## 3. Typographie
- Police principale : `Inter`, avec fallback `system-ui, -apple-system, "Segoe UI", sans-serif`.
- Titres : poids 600 ou 650, sans effets.
- Corps : 14–16 px, interligne 1.45–1.6.
- Métadonnées : 12–13 px, contraste suffisant.
- Nombres/KPI : chiffres tabulaires (`font-variant-numeric: tabular-nums`).

## 4. Espacement et formes
- Échelle d’espacement : 4, 8, 12, 16, 24, 32 px.
- Rayon : 8 px pour contrôles, 12 px pour cartes, 14 px maximum pour grands panneaux.
- Bordures fines ; ombres très légères et réservées à la séparation des niveaux.
- Contenu principal limité à une largeur confortable ; grilles adaptatives.
- Sidebar persistante sur desktop, navigation compacte sur mobile.

## 5. Boutons
- **Primary** : fond bleu `--color-primary-700`, texte blanc ; action principale unique par zone.
- **Secondary** : fond blanc, bordure `--color-border`, texte foncé.
- **Tertiary/Ghost** : transparent, texte bleu.
- **Danger** : rouge uniquement pour suppression ou action destructive.
- Hauteur cible 40 px (compact 32 px), padding horizontal 14–16 px.
- États obligatoires : hover, focus-visible, active, disabled, loading.
- Les libellés doivent être verbaux et précis : « Créer un projet », « Enregistrer les modifications ».

## 6. Composants
- **KPI cards** : intitulé, valeur, variation/contexte, période et formule accessible.
- **Tables** : en-têtes persistants si utile, tri explicite, filtres, pagination, état vide.
- **Status chips** : À faire, En cours, Bloquée, Terminée, En retard.
- **Forms** : label visible, aide contextuelle, validation proche du champ, résumé d’erreur si nécessaire.
- **Charts** : titre, unité, légende, période, état sans données et alternative textuelle.
- **Gantt** : axe temporel lisible, jalons, dépendances et indication de retard.
- **PERT** : nœuds lisibles, flèches orientées, chemin critique distinct avec légende.
- **Modals** : réservées aux confirmations ou tâches courtes ; formulaires complexes sur une page dédiée.

## 7. Structure des écrans
1. Connexion.
2. Tableau de bord global.
3. Liste et détail des projets.
4. Phases, étapes et tâches.
5. Planning Gantt.
6. Réseau PERT.
7. Équipe et affectations.
8. Suivi coûts et qualité.
9. Risques, blocages et décisions.
10. Utilisateurs/administration selon rôle.

## 8. Ergonomie et accessibilité
- Interface en français, dates au format `JJ/MM/AAAA`, nombres localisés en français.
- Navigation clavier et focus visible.
- Contraste conforme aux bonnes pratiques WCAG AA.
- Labels explicites, champs obligatoires signalés, erreurs compréhensibles.
- Pas d’icônes emoji ; utiliser une bibliothèque d’icônes SVG cohérente (par exemple Lucide) ou des SVG locaux.
- Responsive : desktop prioritaire pour les vues de planification, mais usage mobile possible pour consulter et mettre à jour les tâches.
- Prévoir chargement, erreur, succès, vide et absence de permission pour chaque vue.
