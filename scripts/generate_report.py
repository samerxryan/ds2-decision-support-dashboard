from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, ListFlowable, ListItem, KeepTogether, Image
from reportlab.platypus import Preformatted

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Rapport_Technique_DS2.pdf"

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='DocTitle', fontName='Helvetica-Bold', fontSize=20, leading=24, alignment=TA_CENTER, spaceAfter=18, textColor=colors.HexColor('#163a5f')))
styles.add(ParagraphStyle(name='Sub', fontName='Helvetica', fontSize=11, leading=14, alignment=TA_CENTER, spaceAfter=8, textColor=colors.HexColor('#425466')))
styles.add(ParagraphStyle(name='H1c', fontName='Helvetica-Bold', fontSize=14, leading=17, spaceBefore=10, spaceAfter=6, textColor=colors.HexColor('#163a5f')))
styles.add(ParagraphStyle(name='H2c', fontName='Helvetica-Bold', fontSize=11, leading=14, spaceBefore=6, spaceAfter=3, textColor=colors.HexColor('#1f4e79')))
styles.add(ParagraphStyle(name='BodyJ', fontName='Helvetica', fontSize=9.5, leading=12, alignment=TA_JUSTIFY, spaceAfter=5))
styles.add(ParagraphStyle(name='Small', fontName='Helvetica', fontSize=9, leading=11, spaceAfter=4))
styles.add(ParagraphStyle(name='SmallCenter', fontName='Helvetica', fontSize=9, leading=11, alignment=TA_CENTER, spaceAfter=4, textColor=colors.HexColor('#425466')))
styles.add(ParagraphStyle(name='Cell', fontName='Helvetica', fontSize=8.5, leading=10))
styles.add(ParagraphStyle(name='CellHdr', fontName='Helvetica-Bold', fontSize=8.5, leading=10, textColor=colors.white))
styles.add(ParagraphStyle(name='CodeBlock', fontName='Courier', fontSize=8, leading=10, backColor=colors.HexColor('#f5f7fa'), borderPadding=4, spaceAfter=5))


def P(text, style='BodyJ'):
    return Paragraph(text, styles[style])

def H1(text):
    return Paragraph(text, styles['H1c'])

def H2(text):
    return Paragraph(text, styles['H2c'])

def SP(h=0.2):
    return Spacer(1, h*cm)

def bullets(items, style='Small'):
    return ListFlowable([ListItem(P(i, style), leftIndent=8) for i in items], bulletType='bullet', leftIndent=10, bulletFontSize=6)

def numbered(items, style='Small'):
    return ListFlowable([ListItem(P(i, style), leftIndent=8) for i in items], bulletType='1', leftIndent=10)

def make_table(headers, rows, col_widths=None):
    data = [[Paragraph(h, styles['CellHdr']) for h in headers]]
    for row in rows:
        data.append([Paragraph(str(c), styles['Cell']) for c in row])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#163a5f')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f6f8fb')]),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8.5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('INNERGRID', (0,0), (-1,-1), 0.25, colors.HexColor('#cfd8e3')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#9fb3c8')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    return t


FIGURE_NO = [0]
def add_image(path, max_width=17*cm, max_height=18*cm, caption=None):
    p = ROOT / path
    story = []
    if p.exists():
        img = Image(str(p))
        iw, ih = img.imageWidth, img.imageHeight
        scale = min(max_width/iw, max_height/ih, 1.0)
        img.drawWidth = iw * scale
        img.drawHeight = ih * scale
        story.append(img)
        if caption:
            FIGURE_NO[0] += 1
            story.append(P(f"<i>Figure {FIGURE_NO[0]} — {caption}</i>", 'SmallCenter'))
    else:
        story.append(P(f"[Figure manquante : {path}]", 'Small'))
    return story


story = []
# Cover
story.append(Spacer(1, 2.2*cm))
story.append(Paragraph("DS2 — Tableau de bord de conduite de projet", styles['DocTitle']))
story.append(Paragraph("Rapport technique", ParagraphStyle('sub2', parent=styles['Sub'], fontSize=14, spaceAfter=14, textColor=colors.HexColor('#1f4e79'))))
story.append(Paragraph("Application web d’aide à la décision pour le pilotage de projets", styles['Sub']))
story.append(Spacer(1, 0.5*cm))
story.append(make_table(
    ["Élément", "Détail"],
    [
        ["Projet", "DS2 — Tableau de bord de conduite de projet"],
        ["Pile technique", "HTML/CSS/JS (ES modules), Python Flask, PostgreSQL, SQLAlchemy, Alembic, pytest"],
        ["Date du rapport", "12/12/2026"],
        ["Périmètre livré", "Frontend, backend, base de données, tests, scripts, preuves, conception, documentation"],
        ["Comptes démo", "admin@ds2.demo / chef@ds2.demo / membre@ds2.demo / moa@ds2.demo (mot de passe : Demo1234!)"],
    ],
    col_widths=[4.5*cm, 11.5*cm]
))
story.append(Spacer(1, 0.8*cm))
story.append(P("Ce rapport décrit la solution livrée, les choix techniques, le modèle de données, les formules de calcul, les tests réalisés et les preuves disponibles. Les données présentées sont un jeu de démonstration fictif, clairement identifié.", 'BodyJ'))
story.append(PageBreak())

# TOC-like summary
story.append(H1("1. Synthèse de la solution"))
story.append(P("La solution DS2 est une application web de pilotage de projet permettant de structurer des projets en phases et tâches, d’affecter des responsables, de planifier (Gantt/PERT), de suivre les coûts, la qualité, les risques et les décisions, puis de produire des indicateurs d’aide à la décision. L’interface est en français, responsive et orientée usage métier (chef de projet, équipe, MOA, administrateur)."))
story.append(H2("Fonctionnalités livrées"))
story.extend([
    bullets([
        "Authentification par session, protection CSRF, gestion des rôles (administrateur, chef de projet, membre, lecteur/MOA).",
        "Gestion des projets : création, modification, archivage/restauration, membres avec rôles projet (responsable/contributeur/observateur).",
        "Structure projet : phases ordonnées, tâches avec entrées/activités/sorties, responsabilité, priorité, dates prévues/réelles, avancement, coûts, motif de blocage.",
        "Dépendances entre tâches (FS/SS/FF/SF, décalage) avec détection de cycle côté serveur.",
        "Planification : vue Gantt (barres planifiées, progression, jalons/états, dépendances, chemin critique) et vue PERT (réseau, ES/EF/LS/LF, marge, chemin critique).",
        "Suivi : dépenses réelles, contrôles qualité (réussi/échoué/en attente), risques (probabilité/impact/criticité), décisions (contexte, justification, plan d’action, statut).",
        "Tableaux de bord global et projet : KPI, alertes calculées, recommandations, triangle coûts/délais/qualité, synthèse exportable.",
        "Journal d’activité projet (audit) et administration des comptes utilisateurs.",
    ])
])
story.append(H2("Conformité au cahier des charges"))
story.append(make_table(
    ["Exigence", "Implémentation"],
    [
        ["Pile imposée", "HTML/CSS/JS vanilla, Flask, PostgreSQL, SQLAlchemy, Alembic, pytest."],
        ["Pas de données fictives non identifiées", "Jeu de démonstration injecté par commande `seed` ; comptes et projet « démo » explicitement nommés."],
        ["Indicateurs/formules visibles", "Tooltips/formules côté API (metrics) et affichage UI des KPI avec source/formule."],
        ["RBAC côté serveur", "Contrôles sur chaque endpoint (session, rôle global, appartenance projet, rôle projet, affectation tâche)."],
        ["Gantt + PERT", "Services dédiés `schedule_service.py` ; calcul CPM, marges, chemin critique, dépendances typées."],
        ["Tests automatisés", "89 tests pytest passés sur base PostgreSQL `ds2_test` (12/12/2026)."],
        ["Livrables", "frontend/backend/tests/scripts/evidence/Conception/docs/.env.example/README/rapport."],
    ],
    col_widths=[5*cm, 11*cm]
))

story.append(H1("2. Architecture technique"))
story.append(P("L’application suit une architecture web classique : frontend statique modulaire servi par Flask, API REST JSON versionnée (`/api/v1`), couche services métier, ORM SQLAlchemy, base PostgreSQL. Les migrations sont versionnées avec Alembic/Flask-Migrate."))
story.extend(add_image("Conception/06-architecture-globale.png", max_width=16*cm, max_height=8*cm, caption="Figure 1 — Architecture globale."))
story.append(H2("Composants principaux"))
story.append(make_table(
    ["Composant", "Responsabilité"],
    [
        ["Frontend", "Pages HTML, design system CSS, modules JS (API, layout, vues dashboard/projets/tâches/planification/suivi/admin)."],
        ["API Flask", "Validation, auth/CSRF, sérialisation JSON, codes HTTP, erreurs structurées."],
        ["Services", "Permissions RBAC, calcul métriques/alertes, calcul planning CPM/PERT/Gantt, audit."],
        ["PostgreSQL", "Persistance relationnelle, contraintes d’intégrité, index, clés étrangères."],
        ["Tests", "pytest + client Flask + base PostgreSQL de test, migration Alembic en setup."],
    ],
    col_widths=[4*cm, 12*cm]
))

story.append(H1("3. Modèle de données"))
story.append(P("Le schéma relationnel couvre les entités du cahier des charges : utilisateurs, rôles, projets, membres de projet, phases, tâches, dépendances, affectations, coûts, contrôles qualité, risques, décisions et journal d’audit. Les identifiants sont des UUID. Les contraintes (FK, unicité, checks) protègent l’intégrité."))
story.append(make_table(
    ["Table", "Rôle principal"],
    [
        ["users / roles / user_roles", "Comptes, rôles globaux, activation/désactivation."],
        ["projects", "Projet (objectif, dates, budget, devise, statut, propriétaire, archivage)."],
        ["project_members", "Appartenance projet et rôle projet (manager/contributor/viewer)."],
        ["phases", "Phases ordonnées d’un projet."],
        ["tasks", "Tâches : planification, avancement, coûts, statut, blocage, livrables."],
        ["task_dependencies", "Dépendances typées (FS/SS/FF/SF) avec lag, unicité et anti-auto-référence."],
        ["task_assignments", "Affectations utilisateur-tâche avec allocation."],
        ["cost_entries", "Dépenses réelles datées, optionnellement liées à une tâche."],
        ["quality_checks", "Contrôles qualité (pending/passed/failed)."],
        ["risks", "Risques avec probabilité, impact, mitigation, statut."],
        ["decisions", "Décisions tracées avec contexte, justification, action, statut."],
        ["audit_logs", "Journal des actions (acteur, projet, entité, métadonnées)."],
    ],
    col_widths=[4.8*cm, 11.2*cm]
))

story.append(H1("4. Rôles et sécurité"))
story.append(H2("Rôles"))
story.append(make_table(
    ["Rôle", "Droits principaux"],
    [
        ["Administrateur", "Accès global, gestion des utilisateurs/rôles, accès à tous les projets."],
        ["Chef de projet", "Crée/gère ses projets, structure phases/tâches, dépendances, membres, coûts, décisions."],
        ["Membre d'équipe", "Consulte les projets autorisés ; met à jour l’avancement des tâches qui lui sont affectées ; saisit qualité/risques selon droits."],
        ["Lecteur / MOA", "Consultation des projets autorisés, indicateurs, Gantt/PERT, journal."],
    ],
    col_widths=[4*cm, 12*cm]
))
story.append(H2("Mesures de sécurité"))
story.extend([
    bullets([
        "Authentification par session Flask ; cookie HttpOnly, SameSite=Lax.",
        "Protection CSRF : jeton de session exposé par `/api/v1/auth/csrf`, exigé via en-tête `X-CSRF-Token` sur requêtes mutantes.",
        "Contrôle d’accès serveur systématique : `require_user`, appartenance projet, rôle projet, affectation pour l’avancement.",
        "Mots de passe hachés (Werkzeug).",
        "Validation des entrées (types, champs obligatoires, formats, bornes, enums).",
        "En-têtes de sécurité (CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy).",
    ])
])

story.append(H1("5. Planification : Gantt et PERT"))
story.append(P("Le service `schedule_service.py` calcule le réseau PERT/CPM à partir des tâches et dépendances. Les dépendances supportées sont FS, SS, FF, SF avec décalage en jours (lag). Le calcul détecte les cycles (Kahn) et refuse un résultat incohérent. Les dates Gantt utilisent les dates planifiées quand elles existent, sinon une projection dérivée de l’ancrage et des durées."))
story.append(H2("Règles de calcul"))
story.extend([
    bullets([
        "Passe avant : calcul de ES/EF selon contrainte de dépendance + lag.",
        "Passe arrière : calcul de LS/LF depuis la durée totale projet.",
        "Marge totale : `LS - ES` (jours).",
        "Chemin critique : tâches de marge nulle (tolérance numérique).",
        "Tâches sans durée estimée : exclues du réseau, signalées dans les avertissements ; le statut `computable` reflète la complétude.",
        "Ancrage calendaire : date de début du projet, sinon plus ancienne date de début planifiée, sinon aucun ancrage.",
    ])
])
story.extend(add_image("Conception/04-gantt.png", max_width=17*cm, max_height=10*cm, caption="Diagramme de Gantt (planification des phases et tâches du projet de référence)."))
story.extend(add_image("Conception/05-pert.png", max_width=17*cm, max_height=10*cm, caption="Diagramme PERT / chemin critique (même planning, dépendances et marges)."))
story.append(H2("Comparaison entre le diagramme de Gantt et le diagramme PERT"))
story.append(P("Les deux diagrammes représentent le même planning de référence (projet « Portail de suivi des demandes citoyennes ») afin de permettre une lecture complémentaire."))
story.append(make_table(
    ["Critère", "Gantt", "PERT"],
    [
        ["Objectif principal", "Visualiser la planification dans le temps (quand).", "Visualiser les dépendances et le calcul de dates (pourquoi/ordre)."],
        ["Représentation", "Barres horizontales sur un calendrier, progression, jalons.", "Réseau de nœuds/tâches reliés par des dépendances."],
        ["Dépendances", "Visibles par liens, mais moins détaillées pour le calcul.", "Explicites (FS/SS/FF/SF, lag) et utilisées pour le calcul CPM."],
        ["Dates", "Dates planifiées/réelles ou dérivées affichées sur l'axe temps.", "ES/EF/LS/LF calculées (au plus tôt / au plus tard)."],
        ["Chemin critique", "Peut être surligné, mais issu du calcul CPM.", "Résultat central : tâches de marge nulle formant le chemin critique."],
        ["Marges", "Peu visibles directement.", "Marge totale calculée (LS-ES) par tâche."],
        ["Usage décisionnel", "Suivi d'avancement, communication planning, arbitrage de charge.", "Analyse d'impact des retards, identification des tâches non compressibles."],
        ["Complémentarité", "Répond à « où en sommes-nous dans le temps ? »", "Répond à « quelles tâches conditionnent la date finale ? »"],
    ],
    col_widths=[3.5*cm, 6.7*cm, 6.8*cm]
))
story.append(P("Conclusion de comparaison : le Gantt est l'outil de pilotage visuel temporel, tandis que le PERT est l'outil d'analyse logique des dépendances. Dans DS2, le PERT fournit le calcul (marges, chemin critique) et le Gantt fournit la lecture opérationnelle du planning ; les deux vues sont cohérentes car basées sur les mêmes tâches et dépendances."))

story.append(H1("6. Indicateurs et aide à la décision"))
story.append(P("Le service `metrics_service.py` calcule les indicateurs à partir des données réelles de la base. Chaque indicateur expose une formule. Les valeurs non renseignées restent `null` (affichées « non renseigné ») et ne sont pas remplacées par zéro."))
story.append(make_table(
    ["Indicateur", "Formule / règle"],
    [
        ["Avancement", "Somme(avancement_i × poids_i) / Somme(poids_i), poids = durée estimée ou 1."],
        ["Tâches en retard", "Tâches non terminées avec date de fin prévue < date du jour."],
        ["Écart de coût", "Coût réel cumulé − coût prévu cumulé."],
        ["Consommation budget", "Coût réel cumulé / budget projet × 100."],
        ["Taux qualité", "Réussis / (Réussis + Échoués) × 100 ; contrôles en attente exclus."],
        ["Tâches bloquées", "Nombre de tâches au statut bloqué."],
        ["Criticité risque", "Probabilité × Impact (1..5)."],
        ["Alertes", "Règles seuils : retard, blocage, dépassement budget, qualité faible, risque ouvert élevé."],
    ],
    col_widths=[4.5*cm, 11.5*cm]
))
story.append(P("Les alertes incluent un niveau (danger/avertissement/info), un message factuel et une recommandation d’action (replanifier, arbitrer, traiter le blocage, contrôler les coûts, renforcer la qualité, mitiger le risque)."))

story.append(H1("7. Conception UML"))
story.append(P("Les diagrammes suivants sont fournis en PNG et en sources PlantUML dans le dossier `Conception/`."))
story.extend(add_image("Conception/01-use-case-global.png", max_width=16*cm, max_height=8.5*cm, caption="Figure 4 — Cas d’utilisation global."))
story.extend(add_image("Conception/02-use-case-detaille.png", max_width=16*cm, max_height=8.5*cm, caption="Figure 5 — Cas d’utilisation détaillé (pilotage)."))
story.extend(add_image("Conception/03-sequence.png", max_width=16*cm, max_height=8.5*cm, caption="Figure 6 — Séquence de mise à jour d’avancement."))

story.append(H1("8. Vérification fonctionnelle (captures réelles)"))
story.append(P("Les captures suivantes ont été prises sur l'application réelle en exécution (Edge headless, 1400×960 sauf vues mobile) le 12/12/2026. Chaque capture montre le résultat d'une action fonctionnelle."))
story.extend(add_image("evidence/01-login-page.png", max_width=17*cm, max_height=10.5*cm, caption="Page de connexion de l'application."))
story.extend(add_image("evidence/02-login-erreur.png", max_width=17*cm, max_height=10.5*cm, caption="Authentification invalide : message d'erreur affiché."))
story.extend(add_image("evidence/03-dashboard-admin.png", max_width=17*cm, max_height=10.5*cm, caption="Tableau de bord administrateur : KPI, portefeuille, alertes et triangle coûts/délais/qualité."))
story.extend(add_image("evidence/04-projets-liste.png", max_width=17*cm, max_height=10.5*cm, caption="Liste des projets avec recherche/filtres."))
story.extend(add_image("evidence/05-projet-creation-modal.png", max_width=17*cm, max_height=10.5*cm, caption="Formulaire de création d'un projet."))
story.extend(add_image("evidence/07-projet-synthese.png", max_width=17*cm, max_height=10.5*cm, caption="Synthèse projet : indicateurs, alertes et avancement."))
story.extend(add_image("evidence/08-projet-taches.png", max_width=17*cm, max_height=10.5*cm, caption="Onglet Phases et tâches : structure WBS et suivi."))
story.extend(add_image("evidence/09-tache-detail-modal.png", max_width=17*cm, max_height=10.5*cm, caption="Détail d'une tâche (entrées, activités, sorties, dépendances)."))
story.extend(add_image("evidence/10-projet-gantt.png", max_width=17*cm, max_height=10.5*cm, caption="Vue Gantt du projet (planification temporelle)."))
story.extend(add_image("evidence/11-projet-pert.png", max_width=17*cm, max_height=10.5*cm, caption="Vue PERT du projet (dépendances, marges, chemin critique)."))
story.extend(add_image("evidence/12-projet-couts-qualite.png", max_width=17*cm, max_height=10.5*cm, caption="Onglet Coûts et qualité : dépenses et contrôles qualité."))
story.extend(add_image("evidence/13-cout-modal.png", max_width=17*cm, max_height=10.5*cm, caption="Formulaire d'ajout d'une dépense."))
story.extend(add_image("evidence/14-projet-risques-decisions.png", max_width=17*cm, max_height=10.5*cm, caption="Onglet Risques et décisions : registre et traçabilité."))
story.extend(add_image("evidence/15-projet-equipe.png", max_width=17*cm, max_height=10.5*cm, caption="Onglet Équipe : membres et rôles projet."))
story.extend(add_image("evidence/16-projet-journal.png", max_width=17*cm, max_height=10.5*cm, caption="Journal d'activité du projet (audit)."))
story.extend(add_image("evidence/17-admin-utilisateurs.png", max_width=17*cm, max_height=10.5*cm, caption="Administration des utilisateurs."))
story.extend(add_image("evidence/18-admin-nouvel-utilisateur.png", max_width=17*cm, max_height=10.5*cm, caption="Formulaire de création d'utilisateur."))
story.extend(add_image("evidence/19-mobile-dashboard.png", max_width=8*cm, max_height=14*cm, caption="Vue mobile du tableau de bord (responsive)."))
story.extend(add_image("evidence/21-apres-deconnexion.png", max_width=17*cm, max_height=10.5*cm, caption="Après déconnexion : retour à la page de connexion."))

story.append(H1("9. Tests automatisés et validation"))
story.append(P("Les tests automatisés sont exécutés avec pytest contre une base PostgreSQL dédiée (`ds2_test`). Le schéma est recréé par Alembic en début de session, puis les données sont isolées entre tests."))
story.append(make_table(
    ["Suite", "Ce qui est vérifié"],
    [
        ["test_auth.py", "Connexion, session, CSRF, déconnexion, compte désactivé."],
        ["test_projects.py", "CRUD projet, validation, archivage, filtres, membres."],
        ["test_permissions.py", "IDOR/cloisonnement, rôles global/projet, règles d’accès API."],
        ["test_tasks.py", "Phases/tâches, validations, statuts, dépendances, affectations."],
        ["test_schedule.py", "CPM/PERT, marges, chemin critique, dépendances FS/SS/FF/SF, lag, Gantt."],
        ["test_metrics.py", "KPI, retards, budget, qualité, risques, alertes, dashboard global/synthèse."],
        ["test_tracking.py", "Coûts, qualité, risques, décisions, journal."],
        ["test_users.py", "Administration des comptes/rôles/statut."],
        ["test_migrations.py", "Tête Alembic, tables, contraintes/index/FK."],
    ],
    col_widths=[4*cm, 12*cm]
))
story.append(H2("Résultat d’exécution réel"))
story.append(P("<b>Date :</b> 12/12/2026. <b>Commande :</b> <font name='Courier'>python -m pytest tests -v</font>. <b>Résultat :</b> 89 tests passés, 0 échec, 3 avertissements non bloquants (plugin anyio tiers ; dépréciation get_engine du template Alembic/Flask-Migrate). La sortie complète est dans <font name='Courier'>evidence/test-results-raw.txt</font>.", 'Small'))
story.append(H2("Vérification navigateur"))
story.extend([
    bullets([
        "Connexion administrateur et affichage du tableau de bord global (KPI, alertes, triangle coûts/délais/qualité).",
        "Navigation projet « Portail de suivi des demandes citoyennes » : synthèse, Gantt, réseau PERT, coûts, risques, tâches.",
        "Ouverture du détail tâche (modal).",
        "Écran administration utilisateurs.",
        "Création puis suppression d’une dépense de test via l’interface (validation bout-en-bout du formulaire coût).",
        "Capture réelle de la page de connexion fournie (`evidence/01-login.png`).",
    ])
])

story.append(H1("10. Installation et exploitation"))
story.append(H2("Installation"))
story.append(Preformatted("""python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r backend/requirements.txt
Copy-Item .env.example .env
# configurer DATABASE_URL / TEST_DATABASE_URL / SECRET_KEY
cd backend
python -m flask --app run.py db upgrade
python -m flask --app run.py seed
python -m flask --app run.py run --port 5000""", styles['CodeBlock']))
story.append(H2("Comptes de démonstration"))
story.append(make_table(
    ["Rôle", "Email", "Mot de passe"],
    [
        ["Administrateur", "admin@ds2.demo", "Demo1234!"],
        ["Chef de projet", "chef@ds2.demo", "Demo1234!"],
        ["Membre", "membre@ds2.demo", "Demo1234!"],
        ["Lecteur / MOA", "moa@ds2.demo", "Demo1234!"],
    ],
    col_widths=[4*cm, 6*cm, 4*cm]
))

story.append(H1("11. Limites et pistes d’amélioration"))
story.extend([
    bullets([
        "Le PERT utilise un jour calendaire (pas de calendrier ouvré/jours fériés).",
        "Les captures authentifiées automatiques ont été limitées par la visibilité de la fenêtre du navigateur de bureau ; les preuves fournies combinent capture login réelle, résultats pytest bruts et vérification manuelle.",
        "Pistes : calendrier ouvré, notifications, export PDF serveur, gestion documentaire, historique de versions des plannings, intégration SSO/LDAP.",
    ])
])

story.append(H1("12. Conclusion"))
story.append(P("La solution DS2 livrée répond au cahier des charges : application web Flask/PostgreSQL avec frontend vanilla JS, gestion complète des projets/tâches/dépendances, vues Gantt et PERT avec chemin critique, indicateurs coûts/délais/qualité, risques et décisions, sécurité RBAC+CSRF, migrations Alembic, tests pytest réels et documentation de conception. Le jeu de démonstration permet de vérifier immédiatement les scénarios de pilotage et d’aide à la décision."))


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.HexColor('#5f6f82'))
    canvas.drawString(2*cm, 1.2*cm, "DS2 — Rapport technique — 12/12/2026")
    canvas.drawRightString(A4[0]-2*cm, 1.2*cm, f"Page {doc.page}")
    canvas.restoreState()

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm)
doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
print(OUT)
