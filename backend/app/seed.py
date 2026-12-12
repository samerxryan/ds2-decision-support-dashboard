"""Jeu de données de démonstration (fictif) et réexécutable sans doublons."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from .extensions import db
from .models import (
    AuditLog,
    CostEntry,
    Decision,
    Phase,
    Project,
    ProjectMember,
    QualityCheck,
    Risk,
    Role,
    Task,
    TaskAssignment,
    TaskDependency,
    User,
)

DEMO_PASSWORD = "Demo1234!"


def d(offset):
    return date.today() + timedelta(days=offset)


def dec(value):
    return Decimal(str(value))


def get_or_create_role(name, description):
    role = Role.query.filter_by(name=name).first()
    if role is None:
        role = Role(name=name, description=description)
        db.session.add(role)
        db.session.flush()
    return role


def get_or_create_user(full_name, email, job_title, role_names):
    user = User.query.filter(db.func.lower(User.email) == email.lower()).first()
    if user is not None:
        return user
    from .utils.security import hash_password

    user = User(
        full_name=full_name,
        email=email.lower(),
        job_title=job_title,
        password_hash=hash_password(DEMO_PASSWORD),
        is_active=True,
    )
    user.roles = [get_or_create_role(name, name) for name in role_names]
    db.session.add(user)
    db.session.flush()
    return user


def get_or_create_project(name, owner, **fields):
    project = Project.query.filter_by(name=name).first()
    if project is not None:
        return project
    project = Project(name=name, owner_id=owner.id, **fields)
    db.session.add(project)
    db.session.flush()
    db.session.add(ProjectMember(project_id=project.id, user_id=owner.id, project_role="manager"))
    return project


def add_member(project, user, role):
    if ProjectMember.query.filter_by(project_id=project.id, user_id=user.id).first() is None:
        db.session.add(ProjectMember(project_id=project.id, user_id=user.id, project_role=role))


def add_phase(project, name, order, start, end, status="planned", description=None):
    phase = Phase.query.filter_by(project_id=project.id, sequence_order=order).first()
    if phase is not None:
        return phase
    phase = Phase(
        project_id=project.id,
        name=name,
        sequence_order=order,
        start_date=start,
        end_date=end,
        status=status,
        description=description,
    )
    db.session.add(phase)
    db.session.flush()
    return phase


def add_task(phase, title, **fields):
    task = Task.query.filter_by(phase_id=phase.id, title=title).first()
    if task is not None:
        return task
    task = Task(phase_id=phase.id, title=title, **fields)
    db.session.add(task)
    db.session.flush()
    return task


def assign(task, user, allocation=100):
    if TaskAssignment.query.filter_by(task_id=task.id, user_id=user.id).first() is None:
        db.session.add(
            TaskAssignment(task_id=task.id, user_id=user.id, allocation_percent=dec(allocation))
        )


def depend(predecessor, successor, kind="FS", lag=0):
    exists = TaskDependency.query.filter_by(
        predecessor_task_id=predecessor.id, successor_task_id=successor.id
    ).first()
    if exists is None:
        db.session.add(
            TaskDependency(
                predecessor_task_id=predecessor.id,
                successor_task_id=successor.id,
                dependency_type=kind,
                lag_days=lag,
            )
        )


def add_cost(project, label, amount, entry_date, category, user, task=None):
    exists = CostEntry.query.filter_by(project_id=project.id, label=label).first()
    if exists is None:
        db.session.add(
            CostEntry(
                project_id=project.id,
                task_id=task.id if task else None,
                label=label,
                amount=dec(amount),
                entry_date=entry_date,
                category=category,
                created_by=user.id,
            )
        )


def add_quality(project, title, result, criteria, user, task=None, notes=None, checked_at=None):
    exists = QualityCheck.query.filter_by(project_id=project.id, title=title).first()
    if exists is None:
        db.session.add(
            QualityCheck(
                project_id=project.id,
                task_id=task.id if task else None,
                title=title,
                criteria=criteria,
                result=result,
                checked_at=checked_at,
                checked_by=user.id,
                notes=notes,
            )
        )


def add_risk(project, title, probability, impact, status, owner, description, mitigation):
    exists = Risk.query.filter_by(project_id=project.id, title=title).first()
    if exists is None:
        db.session.add(
            Risk(
                project_id=project.id,
                title=title,
                description=description,
                probability=probability,
                impact=impact,
                mitigation_plan=mitigation,
                status=status,
                owner_id=owner.id,
            )
        )


def add_decision(project, title, decision_text, context, rationale, action_plan, status, user, task=None, offset=0):
    exists = Decision.query.filter_by(project_id=project.id, title=title).first()
    if exists is None:
        db.session.add(
            Decision(
                project_id=project.id,
                related_task_id=task.id if task else None,
                title=title,
                context=context,
                decision_text=decision_text,
                rationale=rationale,
                action_plan=action_plan,
                status=status,
                decided_by=user.id,
                decided_at=datetime.now(timezone.utc) - timedelta(days=offset),
            )
        )


def seed_database():
    admin_role = get_or_create_role("admin", "Administrateur de la plateforme")
    get_or_create_role("project_manager", "Responsable de projet et décideur")
    get_or_create_role("team_member", "Membre d'équipe")
    get_or_create_role("viewer", "Lecteur / maîtrise d'ouvrage")

    admin = get_or_create_user("Amine Belhadj", "admin@ds2.demo", "Administrateur", ["admin", "project_manager"])
    pm = get_or_create_user("Salma Trabelsi", "chef@ds2.demo", "Cheffe de projet", ["project_manager"])
    member1 = get_or_create_user("Yassine Kacem", "membre@ds2.demo", "Développeur full-stack", ["team_member"])
    member2 = get_or_create_user("Ines Gharbi", "membre2@ds2.demo", "Analyste QA", ["team_member"])
    viewer = get_or_create_user("Karim Zaidi", "moa@ds2.demo", "Représentant MOA", ["viewer"])

    # ------------------------------------------------------------ Projet A
    project_a = get_or_create_project(
        "Portail de suivi des demandes citoyennes",
        pm,
        description="Digitalisation du suivi des demandes adressées à la municipalité, de la réception à la réponse.",
        objective="Réduire le délai moyen de traitement des demandes de 40 % et fiabiliser le suivi.",
        success_criteria="Délai moyen < 5 jours ; taux de réponse sous 48 h > 90 % ; zéro demande perdue.",
        methodology="sequential",
        status="in_progress",
        start_date=d(-35),
        end_date=d(25),
        budget=dec(48000),
        currency="TND",
    )
    add_member(project_a, member1, "contributor")
    add_member(project_a, member2, "contributor")
    add_member(project_a, viewer, "viewer")

    phase_cadrage = add_phase(project_a, "Cadrage", 1, d(-35), d(-26), "completed", "Analyse du besoin et validation du périmètre.")
    phase_conception = add_phase(project_a, "Conception", 2, d(-26), d(-14), "in_progress", "Architecture, maquettes et cahier de recette.")
    phase_dev = add_phase(project_a, "Développement", 3, d(-14), d(10), "in_progress", "Construction de l'API et de l'interface.")
    phase_recette = add_phase(project_a, "Recette", 4, d(10), d(19), "planned", "Tests fonctionnels et corrections.")
    phase_deploiement = add_phase(project_a, "Déploiement", 5, d(19), d(25), "planned", "Mise en production et transfert de compétences.")

    t_besoins = add_task(
        phase_cadrage,
        "Analyse des besoins",
        description="Entretiens avec les services et synthèse des besoins.",
        entry_criteria="Lettre de mission validée par la MOA.",
        activities="Entretiens, ateliers, analyse des demandes existantes.",
        outputs="Note de besoins validée.",
        responsibility_notes="Cheffe de projet responsable, MOA consultée.",
        status="done",
        priority="high",
        progress=dec(100),
        planned_start=d(-35),
        planned_end=d(-30),
        actual_start=d(-35),
        actual_end=d(-30),
        estimated_duration_days=5,
        planned_cost=dec(1800),
        actual_cost=dec(1950),
    )
    t_faisabilite = add_task(
        phase_cadrage,
        "Étude de faisabilité",
        entry_criteria="Note de besoins validée.",
        activities="Analyse technique, estimation des charges.",
        outputs="Rapport de faisabilité.",
        status="done",
        priority="medium",
        progress=dec(100),
        planned_start=d(-30),
        planned_end=d(-26),
        actual_start=d(-30),
        actual_end=d(-27),
        estimated_duration_days=4,
        planned_cost=dec(1200),
        actual_cost=dec(1200),
    )
    t_architecture = add_task(
        phase_conception,
        "Architecture technique",
        entry_criteria="Rapport de faisabilité approuvé.",
        activities="Modélisation des données, choix techniques.",
        outputs="Schéma d'architecture et modèle de données.",
        status="done",
        priority="high",
        progress=dec(100),
        planned_start=d(-26),
        planned_end=d(-20),
        actual_start=d(-26),
        actual_end=d(-19),
        estimated_duration_days=6,
        planned_cost=dec(2400),
        actual_cost=dec(2600),
    )
    t_maquettes = add_task(
        phase_conception,
        "Maquettes UX/UI",
        entry_criteria="Architecture validée.",
        activities="Wireframes, charte, prototypes.",
        outputs="Maquettes validées et guide de style.",
        status="in_progress",
        priority="high",
        progress=dec(80),
        planned_start=d(-24),
        planned_end=d(-8),
        actual_start=d(-24),
        estimated_duration_days=8,
        planned_cost=dec(2600),
        actual_cost=dec(2400),
    )
    t_recette_cahier = add_task(
        phase_conception,
        "Validation du cahier de recette",
        entry_criteria="Maquettes et besoins disponibles.",
        activities="Rédaction des cas de test, revue MOA.",
        outputs="Cahier de recette signé.",
        responsibility_notes="Validation formelle par la MOA.",
        status="blocked",
        priority="critical",
        progress=dec(35),
        planned_start=d(-12),
        planned_end=d(-5),
        actual_start=d(-12),
        estimated_duration_days=7,
        planned_cost=dec(1500),
        blocked_reason="Attente de la validation de la MOA sur les critères d'acceptation.",
    )
    t_api = add_task(
        phase_dev,
        "Développement de l'API",
        entry_criteria="Architecture technique validée.",
        activities="Implémentation des endpoints REST, tests unitaires.",
        outputs="API documentée et déployée en environnement de test.",
        status="in_progress",
        priority="high",
        progress=dec(55),
        planned_start=d(-14),
        planned_end=d(2),
        actual_start=d(-13),
        estimated_duration_days=16,
        planned_cost=dec(6800),
        actual_cost=dec(4200),
    )
    t_ui = add_task(
        phase_dev,
        "Développement de l'interface",
        entry_criteria="Maquettes validées.",
        activities="Intégration HTML/CSS/JS, composants et écrans.",
        outputs="Interface web fonctionnelle.",
        status="in_progress",
        priority="high",
        progress=dec(40),
        planned_start=d(-12),
        planned_end=d(5),
        actual_start=d(-10),
        estimated_duration_days=17,
        planned_cost=dec(7200),
        actual_cost=dec(3100),
    )
    t_planning = add_task(
        phase_dev,
        "Intégration Gantt et PERT",
        entry_criteria="API des tâches et dépendances disponible.",
        activities="Calcul du chemin critique, rendu graphique.",
        outputs="Vues Gantt et PERT opérationnelles.",
        status="todo",
        priority="medium",
        progress=dec(0),
        planned_start=d(3),
        planned_end=d(10),
        estimated_duration_days=7,
        planned_cost=dec(2600),
    )
    t_tests = add_task(
        phase_dev,
        "Tests automatisés backend",
        entry_criteria="API stabilisée.",
        activities="Tests pytest, jeu de données de test.",
        outputs="Rapport de tests automatisés.",
        status="todo",
        priority="medium",
        progress=dec(0),
        planned_start=d(5),
        planned_end=d(9),
        estimated_duration_days=4,
        planned_cost=dec(1600),
    )
    t_recette = add_task(
        phase_recette,
        "Recette fonctionnelle",
        entry_criteria="Cahier de recette signé et build de test disponible.",
        activities="Exécution des cas de test, consignation des anomalies.",
        outputs="Procès-verbal de recette.",
        status="todo",
        priority="high",
        progress=dec(0),
        planned_start=d(10),
        planned_end=d(16),
        estimated_duration_days=6,
        planned_cost=dec(2200),
    )
    t_corrections = add_task(
        phase_recette,
        "Corrections des anomalies",
        entry_criteria="Anomalies consignées.",
        activities="Correction, tests de non-régression.",
        outputs="Build corrigé et validé.",
        status="todo",
        priority="high",
        progress=dec(0),
        planned_start=d(16),
        planned_end=d(19),
        estimated_duration_days=3,
        planned_cost=dec(1400),
    )
    t_production = add_task(
        phase_deploiement,
        "Mise en production",
        entry_criteria="Recette validée.",
        activities="Déploiement, sauvegarde, vérifications.",
        outputs="Application disponible en production.",
        status="todo",
        priority="critical",
        progress=dec(0),
        planned_start=d(19),
        planned_end=d(22),
        estimated_duration_days=3,
        planned_cost=dec(1800),
    )
    t_formation = add_task(
        phase_deploiement,
        "Formation des utilisateurs",
        entry_criteria="Application en production.",
        activities="Sessions de formation, documentation.",
        outputs="Utilisateurs formés, guide utilisateur.",
        status="todo",
        priority="medium",
        progress=dec(0),
        planned_start=d(20),
        planned_end=d(24),
        estimated_duration_days=4,
        planned_cost=dec(1400),
    )
    t_cloture = add_task(
        phase_deploiement,
        "Clôture et bilan",
        entry_criteria="Formation réalisée.",
        activities="Bilan coûts/délais/qualité, archivage.",
        outputs="Bilan de projet et décisions de clôture.",
        status="todo",
        priority="low",
        progress=dec(0),
        planned_start=d(24),
        planned_end=d(25),
        estimated_duration_days=1,
        planned_cost=dec(700),
    )

    depend(t_besoins, t_faisabilite)
    depend(t_faisabilite, t_architecture)
    depend(t_architecture, t_maquettes)
    depend(t_maquettes, t_recette_cahier)
    depend(t_architecture, t_api)
    depend(t_maquettes, t_ui)
    depend(t_api, t_planning)
    depend(t_ui, t_planning)
    depend(t_api, t_tests)
    depend(t_ui, t_tests)
    depend(t_recette_cahier, t_recette)
    depend(t_planning, t_recette)
    depend(t_tests, t_recette)
    depend(t_recette, t_corrections)
    depend(t_corrections, t_production)
    depend(t_production, t_formation)
    depend(t_formation, t_cloture)

    assign(t_besoins, pm)
    assign(t_besoins, viewer, 20)
    assign(t_faisabilite, pm)
    assign(t_architecture, member1)
    assign(t_maquettes, member1)
    assign(t_recette_cahier, member2)
    assign(t_api, member1)
    assign(t_ui, member1)
    assign(t_planning, member1)
    assign(t_tests, member2)
    assign(t_recette, member2)
    assign(t_corrections, member1)
    assign(t_production, member1)
    assign(t_formation, pm)
    assign(t_cloture, pm)

    add_cost(project_a, "Ateliers de cadrage (salle et restauration)", 850, d(-34), "Logistique", pm, t_besoins)
    add_cost(project_a, "Prestation UX/UI", 4200, d(-20), "Sous-traitance", pm, t_maquettes)
    add_cost(project_a, "Licences serveur (1 an)", 3600, d(-18), "Infrastructure", pm)
    add_cost(project_a, "Journées de développement", 9300, d(-6), "Personnel", pm, t_api)
    add_cost(project_a, "Audit qualité intermédiaire", 1800, d(-10), "Qualité", pm, t_recette_cahier)

    add_quality(project_a, "Validation de la note de besoins", "passed", "Toutes les parties prenantes ont validé la note.", pm, t_besoins, checked_at=datetime.now(timezone.utc) - timedelta(days=29))
    add_quality(project_a, "Revue de l'architecture", "passed", "Architecture conforme aux exigences de sécurité.", member1, t_architecture, checked_at=datetime.now(timezone.utc) - timedelta(days=20))
    add_quality(project_a, "Contrôle d'accessibilité des maquettes", "failed", "Contraste insuffisant sur 3 écrans.", member2, t_maquettes, notes="Corrections demandées avant développement.", checked_at=datetime.now(timezone.utc) - timedelta(days=9))
    add_quality(project_a, "Revue de code API", "pending", "Respect des conventions et couverture de tests.", member2, t_api)
    add_quality(project_a, "Validation du guide de style", "passed", "Charte graphique conforme.", pm, t_maquettes, checked_at=datetime.now(timezone.utc) - timedelta(days=7))

    add_risk(project_a, "Retard de validation MOA", 4, 5, "open", pm, "La validation du cahier de recette est bloquée depuis une semaine.", "Relance formelle, réunion de validation planifiée, escalade au comité de pilotage.")
    add_risk(project_a, "Indisponibilité d'un développeur", 3, 4, "open", member1, "Risque de congestion sur la phase de développement.", "Documentation du code, binôme de secours identifié.")
    add_risk(project_a, "Dérive du périmètre", 2, 4, "mitigated", admin, "Demandes additionnelles de la MOA.", "Comité de changement et estimation systématique des impacts.")

    add_decision(project_a, "Prioriser l'API avant la finalisation des maquettes", "Démarrer le développement de l'API avec les écrans déjà validés.", "La validation des maquettes prend du retard.", "Préserver le chemin critique de la phase de développement.", "Gel des écrans non validés, revue hebdomadaire avec la MOA.", "implemented", pm, t_api, offset=6)
    add_decision(project_a, "Escalade du blocage de validation MOA", "Planifier une réunion de validation contraignante sous 48 h.", "Cahier de recette bloqué depuis 7 jours.", "Le blocage menace la date de recette.", "Convocation du comité de pilotage et validation partielle des critères.", "approved", pm, t_recette_cahier, offset=1)

    # ------------------------------------------------------------ Projet B
    project_b = get_or_create_project(
        "Application mobile de réservation",
        admin,
        description="Réservation de salles municipales depuis un smartphone.",
        objective="Permettre la réservation en ligne 24 h/24 avec confirmation immédiate.",
        success_criteria="Taux de réservation en ligne > 60 % ; disponibilité > 99 %.",
        methodology="agile",
        status="in_progress",
        start_date=d(-20),
        end_date=d(40),
        budget=dec(32000),
        currency="TND",
    )
    add_member(project_b, member1, "contributor")
    add_member(project_b, member2, "contributor")

    sprint1 = add_phase(project_b, "Sprint 1 — Socle", 1, d(-20), d(-6), "completed", "Authentification et catalogue des salles.")
    sprint2 = add_phase(project_b, "Sprint 2 — Réservation", 2, d(-6), d(8), "in_progress", "Parcours de réservation et paiement.")
    sprint3 = add_phase(project_b, "Sprint 3 — Stabilisation", 3, d(8), d(30), "planned", "Tests, performance et mise en ligne.")
    livraison = add_phase(project_b, "Livraison", 4, d(30), d(40), "planned", "Déploiement et accompagnement.")

    b_auth = add_task(sprint1, "Authentification des usagers", status="done", priority="high", progress=dec(100), planned_start=d(-20), planned_end=d(-14), actual_start=d(-20), actual_end=d(-15), estimated_duration_days=6, planned_cost=dec(2800), actual_cost=dec(2900), outputs="Connexion sécurisée opérationnelle.")
    b_catalogue = add_task(sprint1, "Catalogue des salles", status="done", priority="medium", progress=dec(100), planned_start=d(-14), planned_end=d(-6), actual_start=d(-14), actual_end=d(-7), estimated_duration_days=8, planned_cost=dec(3600), actual_cost=dec(3500), outputs="Liste des salles avec photos et capacités.")
    b_reservation = add_task(sprint2, "Parcours de réservation", status="in_progress", priority="high", progress=dec(60), planned_start=d(-6), planned_end=d(8), actual_start=d(-6), estimated_duration_days=14, planned_cost=dec(5200), actual_cost=dec(2200), outputs="Réservation avec confirmation.")
    b_paiement = add_task(sprint2, "Intégration du paiement", status="in_progress", priority="high", progress=dec(25), planned_start=d(-2), planned_end=d(8), actual_start=d(-2), estimated_duration_days=10, planned_cost=dec(3000), actual_cost=dec(900), outputs="Paiement en ligne sécurisé.")
    b_tests = add_task(sprint3, "Tests de performance", status="todo", priority="medium", progress=dec(0), planned_start=d(9), planned_end=d(18), estimated_duration_days=9, planned_cost=dec(2400), outputs="Rapport de performance.")
    b_accessibilite = add_task(sprint3, "Mise en accessibilité", status="todo", priority="medium", progress=dec(0), planned_start=d(10), planned_end=d(20), estimated_duration_days=10, planned_cost=dec(1800), outputs="Conformité WCAG AA.")
    b_deploiement = add_task(livraison, "Déploiement en production", status="todo", priority="critical", progress=dec(0), planned_start=d(30), planned_end=d(34), estimated_duration_days=4, planned_cost=dec(1500), outputs="Application disponible.")
    b_support = add_task(livraison, "Support de lancement", status="todo", priority="low", progress=dec(0), planned_start=d(34), planned_end=d(40), estimated_duration_days=6, planned_cost=dec(900), outputs="Équipe support formée.")

    depend(b_auth, b_catalogue)
    depend(b_catalogue, b_reservation)
    depend(b_reservation, b_paiement)
    depend(b_reservation, b_tests)
    depend(b_paiement, b_tests)
    depend(b_tests, b_accessibilite)
    depend(b_accessibilite, b_deploiement)
    depend(b_deploiement, b_support)

    assign(b_auth, member1)
    assign(b_catalogue, member1)
    assign(b_reservation, member1)
    assign(b_paiement, member2)
    assign(b_tests, member2)
    assign(b_accessibilite, member2)
    assign(b_deploiement, admin)
    assign(b_support, admin)

    add_cost(project_b, "Infrastructure cloud (trimestre)", 2400, d(-15), "Infrastructure", admin)
    add_cost(project_b, "Sous-traitance paiement", 1900, d(-3), "Sous-traitance", admin, b_paiement)
    add_cost(project_b, "Design de l'application", 2800, d(-18), "Prestation", admin)

    add_quality(project_b, "Test d'authentification", "passed", "Tests de sécurité OWASP de base.", member2, b_auth, checked_at=datetime.now(timezone.utc) - timedelta(days=14))
    add_quality(project_b, "Revue du parcours de réservation", "pending", "Parcours complet sans erreur.", member2, b_reservation)
    add_quality(project_b, "Contrôle de performance du catalogue", "passed", "Temps de chargement < 2 s.", member2, b_catalogue, checked_at=datetime.now(timezone.utc) - timedelta(days=6))

    add_risk(project_b, "Dépendance au prestataire de paiement", 3, 4, "open", admin, "Intégration soumise au délai du prestataire.", "Suivi hebdomadaire et solution de repli manuelle.")
    add_decision(project_b, "Reporter l'accessibilité après la recette", "L'accessibilité est planifiée après les tests de performance.", "Contrainte de délai sur le sprint 3.", "Livrer d'abord le parcours critique.", "Audit d'accessibilité externalisé avant la mise en production.", "proposed", admin, b_accessibilite, offset=2)

    # ------------------------------------------------------------ Projet C
    project_c = get_or_create_project(
        "Refonte du site institutionnel",
        pm,
        description="Modernisation du site public et migration des contenus.",
        objective="Améliorer la lisibilité et l'accès à l'information publique.",
        success_criteria="Taux de rebond < 45 % ; site conforme RGAA.",
        methodology="hybrid",
        status="completed",
        start_date=d(-90),
        end_date=d(-20),
        budget=dec(15000),
        currency="TND",
    )
    add_member(project_c, member2, "contributor")
    c_contenu = add_phase(project_c, "Migration des contenus", 1, d(-90), d(-60), "completed")
    c_refonte = add_phase(project_c, "Refonte visuelle", 2, d(-60), d(-35), "completed")
    c_mise_en_ligne = add_phase(project_c, "Mise en ligne", 3, d(-35), d(-20), "completed")

    c_audit = add_task(c_contenu, "Audit des contenus existants", status="done", priority="medium", progress=dec(100), planned_start=d(-90), planned_end=d(-80), actual_start=d(-90), actual_end=d(-79), estimated_duration_days=10, planned_cost=dec(1500), actual_cost=dec(1600), outputs="Inventaire des contenus.")
    c_migration = add_task(c_contenu, "Migration des contenus", status="done", priority="high", progress=dec(100), planned_start=d(-80), planned_end=d(-60), actual_start=d(-79), actual_end=d(-61), estimated_duration_days=20, planned_cost=dec(3000), actual_cost=dec(2900), outputs="Contenus migrés.")
    c_design = add_task(c_refonte, "Nouveau design", status="done", priority="high", progress=dec(100), planned_start=d(-60), planned_end=d(-45), actual_start=d(-59), actual_end=d(-44), estimated_duration_days=15, planned_cost=dec(2500), actual_cost=dec(2600), outputs="Charte et gabarits.")
    c_integration = add_task(c_refonte, "Intégration front-end", status="done", priority="high", progress=dec(100), planned_start=d(-45), planned_end=d(-35), actual_start=d(-44), actual_end=d(-34), estimated_duration_days=10, planned_cost=dec(2000), actual_cost=dec(2100), outputs="Site intégré.")
    c_recette = add_task(c_mise_en_ligne, "Recette et mise en ligne", status="done", priority="critical", progress=dec(100), planned_start=d(-35), planned_end=d(-25), actual_start=d(-34), actual_end=d(-24), estimated_duration_days=10, planned_cost=dec(1800), actual_cost=dec(1750), outputs="Site en production.")
    c_bilan = add_task(c_mise_en_ligne, "Bilan de projet", status="done", priority="low", progress=dec(100), planned_start=d(-25), planned_end=d(-20), actual_start=d(-24), actual_end=d(-20), estimated_duration_days=5, planned_cost=dec(600), actual_cost=dec(600), outputs="Bilan et leçons apprises.")

    depend(c_audit, c_migration)
    depend(c_migration, c_design)
    depend(c_design, c_integration)
    depend(c_integration, c_recette)
    depend(c_recette, c_bilan)

    assign(c_audit, member2)
    assign(c_migration, member2)
    assign(c_design, member2)
    assign(c_integration, member2)
    assign(c_recette, pm)
    assign(c_bilan, pm)

    add_cost(project_c, "Agence de design", 5200, d(-50), "Sous-traitance", pm)
    add_cost(project_c, "Hébergement et nom de domaine", 900, d(-30), "Infrastructure", pm)
    add_cost(project_c, "Migration de contenus", 3400, d(-65), "Personnel", pm)

    add_quality(project_c, "Contrôle RGAA", "passed", "Conformité accessibilité vérifiée.", member2, c_recette, checked_at=datetime.now(timezone.utc) - timedelta(days=30))
    add_quality(project_c, "Recette MOA", "passed", "Validation fonctionnelle complète.", pm, c_recette, checked_at=datetime.now(timezone.utc) - timedelta(days=26))
    add_quality(project_c, "Test de charge", "passed", "500 utilisateurs simultanés.", member2, c_recette, checked_at=datetime.now(timezone.utc) - timedelta(days=28))

    add_decision(project_c, "Clôturer le projet après validation MOA", "Le projet est clôturé, les garanties sont transférées à l'exploitation.", "Toutes les recettes sont passées.", "Les critères de succès sont atteints.", "Archivage et transfert de maintenance.", "implemented", pm, c_recette, offset=20)

    if AuditLog.query.count() == 0:
        entries = [
            ("project.created", "project", project_a.id, project_a.id, {"name": project_a.name}, 35),
            ("project.created", "project", project_b.id, project_b.id, {"name": project_b.name}, 20),
            ("decision.created", "decision", None, project_a.id, {"title": "Prioriser l'API avant la finalisation des maquettes"}, 6),
            ("task.progress_updated", "task", t_api.id, project_a.id, {"progress": 55, "status": "in_progress"}, 2),
            ("quality.created", "quality_check", None, project_a.id, {"title": "Contrôle d'accessibilité des maquettes", "result": "failed"}, 9),
        ]
        for action, entity_type, entity_id, project_id, meta, days_ago in entries:
            db.session.add(
                AuditLog(
                    actor_id=pm.id,
                    project_id=project_id,
                    action=action,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    meta=meta,
                    created_at=datetime.now(timezone.utc) - timedelta(days=days_ago),
                )
            )

    db.session.commit()
    return {
        "users": User.query.count(),
        "projects": Project.query.count(),
        "tasks": Task.query.count(),
    }
