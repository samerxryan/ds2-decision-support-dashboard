# Database Schema — PostgreSQL

## 1. Principes
- PostgreSQL, clés primaires UUID, timestamps `created_at` et `updated_at`.
- Contraintes `NOT NULL`, `CHECK`, `UNIQUE` et clés étrangères.
- Montants en `NUMERIC(12,2)` avec devise définie au niveau projet.
- Pourcentage d’avancement en `NUMERIC(5,2)` borné entre 0 et 100.
- Suppression logique/archivage pour les entités métier importantes.
- Index sur clés étrangères, statuts, dates et champs de recherche.

## 2. Tables

### `users`
- `id UUID PK`
- `full_name VARCHAR(150) NOT NULL`
- `email VARCHAR(255) UNIQUE NOT NULL`
- `password_hash TEXT NOT NULL`
- `is_active BOOLEAN NOT NULL DEFAULT TRUE`
- `created_at`, `updated_at TIMESTAMPTZ`

### `roles`
- `id UUID PK`
- `name VARCHAR(40) UNIQUE NOT NULL` — admin, project_manager, team_member, viewer
- `description TEXT`

### `user_roles`
- `user_id UUID FK -> users.id`
- `role_id UUID FK -> roles.id`
- PK composite (`user_id`, `role_id`)

### `projects`
- `id UUID PK`
- `name VARCHAR(180) NOT NULL`
- `description TEXT`
- `objective TEXT`
- `methodology VARCHAR(40)`
- `status VARCHAR(30) NOT NULL`
- `start_date DATE`
- `end_date DATE`
- `budget NUMERIC(12,2)`
- `currency CHAR(3) DEFAULT 'TND'`
- `owner_id UUID FK -> users.id`
- `created_at`, `updated_at`, `archived_at`
- CHECK `budget IS NULL OR budget >= 0`
- CHECK `end_date IS NULL OR start_date IS NULL OR end_date >= start_date`

### `project_members`
- `id UUID PK`
- `project_id UUID FK -> projects.id`
- `user_id UUID FK -> users.id`
- `project_role VARCHAR(40)`
- `joined_at TIMESTAMPTZ`
- UNIQUE (`project_id`, `user_id`)

### `phases`
- `id UUID PK`
- `project_id UUID FK -> projects.id`
- `name VARCHAR(160) NOT NULL`
- `description TEXT`
- `sequence_order INTEGER NOT NULL`
- `start_date DATE`
- `end_date DATE`
- `status VARCHAR(30) NOT NULL`
- UNIQUE (`project_id`, `sequence_order`)

### `tasks`
- `id UUID PK`
- `phase_id UUID FK -> phases.id`
- `title VARCHAR(180) NOT NULL`
- `description TEXT`
- `entry_criteria TEXT`
- `activities TEXT`
- `outputs TEXT`
- `responsibility_notes TEXT`
- `status VARCHAR(30) NOT NULL`
- `priority VARCHAR(20) NOT NULL`
- `progress NUMERIC(5,2) NOT NULL DEFAULT 0`
- `planned_start DATE`
- `planned_end DATE`
- `actual_start DATE`
- `actual_end DATE`
- `estimated_duration_days INTEGER`
- `planned_cost NUMERIC(12,2)`
- `actual_cost NUMERIC(12,2)`
- `created_at`, `updated_at`
- CHECK progress between 0 and 100
- CHECK duration is null or >= 0
- CHECK costs are null or >= 0

### `task_dependencies`
- `id UUID PK`
- `predecessor_task_id UUID FK -> tasks.id`
- `successor_task_id UUID FK -> tasks.id`
- `dependency_type VARCHAR(2) NOT NULL DEFAULT 'FS'` — FS, SS, FF, SF
- `lag_days INTEGER NOT NULL DEFAULT 0`
- UNIQUE (`predecessor_task_id`, `successor_task_id`)
- CHECK predecessor != successor
- Application service must reject cycles and cross-project dependencies.

### `task_assignments`
- `id UUID PK`
- `task_id UUID FK -> tasks.id`
- `user_id UUID FK -> users.id`
- `allocation_percent NUMERIC(5,2) DEFAULT 100`
- `assigned_at TIMESTAMPTZ`
- UNIQUE (`task_id`, `user_id`)
- CHECK allocation between 0 and 100

### `cost_entries`
- `id UUID PK`
- `project_id UUID FK -> projects.id`
- `task_id UUID NULL FK -> tasks.id`
- `label VARCHAR(180) NOT NULL`
- `amount NUMERIC(12,2) NOT NULL`
- `entry_date DATE NOT NULL`
- `category VARCHAR(60)`
- `created_by UUID FK -> users.id`
- CHECK amount >= 0

### `quality_checks`
- `id UUID PK`
- `project_id UUID FK -> projects.id`
- `task_id UUID NULL FK -> tasks.id`
- `title VARCHAR(180) NOT NULL`
- `criteria TEXT`
- `result VARCHAR(20) NOT NULL` — passed, failed, pending
- `checked_at TIMESTAMPTZ`
- `checked_by UUID FK -> users.id`
- `notes TEXT`

### `risks`
- `id UUID PK`
- `project_id UUID FK -> projects.id`
- `title VARCHAR(180) NOT NULL`
- `description TEXT`
- `probability SMALLINT`
- `impact SMALLINT`
- `mitigation_plan TEXT`
- `status VARCHAR(30) NOT NULL`
- `owner_id UUID FK -> users.id`
- CHECK probability and impact between 1 and 5 when present

### `decisions`
- `id UUID PK`
- `project_id UUID FK -> projects.id`
- `related_task_id UUID NULL FK -> tasks.id`
- `title VARCHAR(180) NOT NULL`
- `context TEXT`
- `decision_text TEXT NOT NULL`
- `rationale TEXT`
- `action_plan TEXT`
- `status VARCHAR(30) NOT NULL`
- `decided_by UUID FK -> users.id`
- `decided_at TIMESTAMPTZ`

### `audit_logs`
- `id UUID PK`
- `actor_id UUID NULL FK -> users.id`
- `project_id UUID NULL FK -> projects.id`
- `action VARCHAR(100) NOT NULL`
- `entity_type VARCHAR(80) NOT NULL`
- `entity_id UUID`
- `metadata JSONB`
- `created_at TIMESTAMPTZ NOT NULL`

## 3. Relations
```mermaid
erDiagram
  USERS ||--o{ USER_ROLES : has
  ROLES ||--o{ USER_ROLES : grants
  USERS ||--o{ PROJECTS : owns
  USERS ||--o{ PROJECT_MEMBERS : joins
  PROJECTS ||--o{ PROJECT_MEMBERS : includes
  PROJECTS ||--o{ PHASES : contains
  PHASES ||--o{ TASKS : contains
  TASKS ||--o{ TASK_DEPENDENCIES : predecessor
  TASKS ||--o{ TASK_DEPENDENCIES : successor
  TASKS ||--o{ TASK_ASSIGNMENTS : assigned
  USERS ||--o{ TASK_ASSIGNMENTS : works
  PROJECTS ||--o{ COST_ENTRIES : records
  PROJECTS ||--o{ QUALITY_CHECKS : verifies
  PROJECTS ||--o{ RISKS : tracks
  PROJECTS ||--o{ DECISIONS : records
```

## 4. Règles d’intégrité métier
- Une phase appartient à un seul projet ; une tâche appartient à une seule phase.
- Les deux tâches d’une dépendance doivent appartenir au même projet.
- Une tâche ne peut dépendre d’elle-même et le graphe des dépendances doit rester acyclique.
- Un membre affecté doit être membre actif du projet.
- La progression est comprise entre 0 et 100 ; une tâche terminée doit normalement être à 100 %.
- Les coûts ne peuvent pas être négatifs.
- Les dates réelles et prévues doivent être cohérentes ; toute exception doit être explicitement autorisée.
- Les données archivées restent disponibles pour l’historique et les rapports.

## 5. Index recommandés
Index sur `projects.owner_id`, `project_members.user_id`, `phases.project_id`, `tasks.phase_id`, `tasks.status`, `tasks.planned_end`, les deux colonnes de dépendance, `task_assignments.user_id`, `cost_entries.project_id`, `quality_checks.project_id` et `audit_logs.created_at`.
