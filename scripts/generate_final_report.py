import os
from pathlib import Path
from docx import Document
from docx.shared import Inches, Cm, Pt, RGBColor
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement
import win32com.client

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / 'Livrable_Final'
OUT_DIR.mkdir(exist_ok=True)
DOCX = OUT_DIR / 'Rapport_Technique_DS2_Final.docx'
PDF = OUT_DIR / 'Rapport_Technique_DS2_Final.pdf'

def set_font(run, name='Calibri', size=11, bold=False, italic=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color

def set_para_format(p, before=0, after=6, line=None, align=None, indent=None):
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    if line:
        p.paragraph_format.line_spacing = line
    if align is not None:
        p.alignment = align
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)

def add_para(doc, text='', style='Normal', size=11, bold=False, italic=False, color=None, align=None, before=0, after=6, line=1.15, indent=None, font='Calibri'):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    set_para_format(p, before=before, after=after, line=line, indent=indent)
    if text:
        run = p.add_run(text)
        set_font(run, name=font, size=size, bold=bold, italic=italic, color=color)
    return p

def add_mixed_para(doc, parts, align=None, before=0, after=6, line=1.15, indent=None, style='Normal'):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    set_para_format(p, before=before, after=after, line=line, indent=indent)
    for text, opts in parts:
        run = p.add_run(text)
        set_font(run, **opts)
    return p

def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    if level == 0:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_para_format(p, before=0, after=12, line=1.1)
        run = p.add_run(text)
        set_font(run, size=20, bold=True, color=RGBColor(0x16,0x3A,0x5F))
        return p
    sizes = {1: 16, 2: 13, 3: 11.5}
    colors = {1: RGBColor(0x16,0x3A,0x5F), 2: RGBColor(0x1F,0x4E,0x79), 3: RGBColor(0x2C,0x3E,0x50)}
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_para_format(p, before=10 if level==1 else 6, after=4, line=1.15)
    run = p.add_run(text)
    set_font(run, size=sizes.get(level,11), bold=True, color=colors.get(level))
    # outline level
    pPr = p._p.get_or_add_pPr()
    out = OxmlElement('w:outlineLvl')
    out.set(qn('w:val'), str(level-1))
    pPr.append(out)
    return p

def add_bullets(doc, items, size=10.5):
    for item in items:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        set_para_format(p, before=0, after=2, line=1.15, indent=0.8)
        pPr = p._p.get_or_add_pPr()
        numPr = OxmlElement('w:numPr')
        ilvl = OxmlElement('w:ilvl'); ilvl.set(qn('w:val'),'0')
        numId = OxmlElement('w:numId'); numId.set(qn('w:val'),'1')
        numPr.append(ilvl); numPr.append(numId); pPr.append(numPr)
        run = p.add_run(item)
        set_font(run, size=size)

def set_cell_shading(cell, color_hex):
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color_hex)
    cell._tc.get_or_add_tcPr().append(shading)

def add_table(doc, headers, rows, col_widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = t.rows[0].cells
    for i,h in enumerate(headers):
        hdr_cells[i].text = h
        set_cell_shading(hdr_cells[i], '163A5F')
        for para in hdr_cells[i].paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            set_para_format(para, before=2, after=2, line=1)
            for run in para.runs:
                set_font(run, size=9.5, bold=True, color=RGBColor(0xFF,0xFF,0xFF))
    for r_idx, row in enumerate(rows):
        row_cells = t.add_row().cells
        for i, val in enumerate(row):
            row_cells[i].text = str(val)
            bg = 'F6F8FB' if r_idx % 2 == 0 else 'FFFFFF'
            set_cell_shading(row_cells[i], bg)
            for para in row_cells[i].paragraphs:
                set_para_format(para, before=2, after=2, line=1)
                for run in para.runs:
                    set_font(run, size=9.5)
    if col_widths:
        for row in t.rows:
            for idx,width in enumerate(col_widths):
                row.cells[idx].width = width
    doc.add_paragraph() # spacing
    return t

fig_counter = [0]
def add_figure(doc, image_rel_path, caption, width_cm=16.5, max_height_cm=12.0):
    path = ROOT / image_rel_path
    if not path.exists():
        add_para(doc, f"[Figure manquante : {image_rel_path}]", size=10, italic=True, color=RGBColor(0x99,0x00,0x00))
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para_format(p, before=4, after=2, line=1)
    run = p.add_run()
    # only width set => aspect ratio preserved by python-docx
    run.add_picture(str(path), width=Cm(width_cm))
    fig_counter[0] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para_format(cap, before=0, after=8, line=1.15)
    run = cap.add_run(f"Figure {fig_counter[0]} — {caption}")
    set_font(run, size=9.5, italic=True, color=RGBColor(0x44,0x44,0x44))

def add_page_break(doc):
    doc.add_page_break()

def build():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)

    # styles normal
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style._element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = 1.15

    # COVER
    for _ in range(2): add_para(doc, '')
    add_para(doc, 'RAPPORT TECHNIQUE', size=13, bold=True, color=RGBColor(0x1F,0x4E,0x79), align=WD_ALIGN_PARAGRAPH.CENTER, after=6, before=0)
    add_para(doc, 'DS2 — Tableau de bord de conduite de projet', size=26, bold=True, color=RGBColor(0x16,0x3A,0x5F), align=WD_ALIGN_PARAGRAPH.CENTER, after=8, line=1.1)
    add_para(doc, "Application web d’aide à la décision pour le pilotage de projets", size=13, color=RGBColor(0x42,0x54,0x66), align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
    # decorative line
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para_format(p, before=0, after=18)
    run = p.add_run('_' * 78)
    set_font(run, size=10, color=RGBColor(0x9F,0xB3,0xC8))

    add_para(doc, 'Réalisé par :', size=11, color=RGBColor(0x42,0x54,0x66), align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    add_para(doc, 'Samer Rayen Ncib', size=18, bold=True, color=RGBColor(0x16,0x3A,0x5F), align=WD_ALIGN_PARAGRAPH.CENTER, after=18)

    add_table(doc, ['Élément', 'Détail'], [
        ['Projet', 'DS2 — Tableau de bord de conduite de projet'],
        ['Auteur', 'Samer Rayen Ncib'],
        ['Date de soumission', '12/12/2026'],
        ['Année universitaire', '[À compléter]'],
        ['Encadrant / Professeur', '[À compléter]'],
        ['Établissement / Département', '[À compléter]'],
        ['Pile technologique', 'HTML, CSS, JavaScript (ES modules), Python Flask, PostgreSQL, SQLAlchemy, Alembic, pytest'],
    ], col_widths=[Cm(5), Cm(11)])

    add_para(doc, "Ce rapport présente la conception, la réalisation, les tests et les preuves de fonctionnement de l’application DS2. Les données affichées dans les captures correspondent au jeu de démonstration fictif intégré au projet.", size=10.5, italic=True, color=RGBColor(0x42,0x54,0x66), align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=6, after=6)
    add_page_break(doc)

    # Manual TOC (reliable without Word heading styles)
    add_heading(doc, 'Table des matières', 1)
    toc = [
        ('CHAPITRE 1 — Présentation générale du projet', 0, True),
        ('1.1 Introduction et contexte', 0.5, False),
        ('1.2 Problématique', 0.5, False),
        ('1.3 Idée générale et objectifs', 0.5, False),
        ('1.4 Résultats attendus', 0.5, False),
        ('1.5 Exigences fonctionnelles', 0.5, False),
        ('1.6 Exigences non fonctionnelles', 0.5, False),
        ('1.7 Acteurs et rôles', 0.5, False),
        ('1.8 Choix technologiques et justifications', 0.5, False),
        ('1.9 Architecture générale', 0.5, False),
        ('1.10 Base de données et sécurité', 0.5, False),
        ('CHAPITRE 2 — Étude et conception', 0, True),
        ('2.1 Architecture applicative', 0.5, False),
        ('2.2 Diagramme global des cas d’utilisation', 0.5, False),
        ('2.3 Diagramme détaillé des cas d’utilisation', 0.5, False),
        ('2.4 Diagramme de séquence', 0.5, False),
        ('2.5 Conception de la base de données', 0.5, False),
        ('2.6 Diagramme de Gantt', 0.5, False),
        ('2.7 Diagramme PERT', 0.5, False),
        ('2.8 Comparaison entre le diagramme de Gantt et le diagramme PERT', 0.5, False),
        ('CHAPITRE 3 — Réalisation, implémentation et tests', 0, True),
        ('3.1 Environnement de développement', 0.5, False),
        ('3.2 Implémentation frontend', 0.5, False),
        ('3.3 Implémentation backend et base de données', 0.5, False),
        ('3.4 Authentification, autorisation et sécurité', 0.5, False),
        ('3.5 Gestion des projets, phases et tâches', 0.5, False),
        ('3.6 Planification Gantt et PERT', 0.5, False),
        ('3.7 Coûts, qualité, risques et décisions', 0.5, False),
        ('3.8 Équipe, journal et administration', 0.5, False),
        ('3.9 Interface responsive', 0.5, False),
        ('3.10 Tests automatisés', 0.5, False),
        ('3.11 Vérifications fonctionnelles par navigateur', 0.5, False),
        ('3.12 Résultats et limites', 0.5, False),
        ('Conclusion générale', 0, True),
    ]
    for label, indent, bold in toc:
        add_para(doc, label, size=11 if bold else 10.5, bold=bold, color=RGBColor(0x16,0x3A,0x5F) if bold else RGBColor(0x22,0x22,0x22), before=2 if bold else 0, after=2, indent=indent)
    add_page_break(doc)

    # CHAPTER 1
    add_heading(doc, 'CHAPITRE 1 — Présentation générale du projet', 1)
    add_para(doc, "Ce chapitre présente le contexte du projet DS2, la problématique adressée, les objectifs, les acteurs, les exigences, les choix technologiques ainsi que l’architecture générale retenue.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    add_heading(doc, '1.1 Introduction et contexte', 2)
    add_para(doc, "La conduite de projet exige une vision claire de l’avancement, des délais, des coûts, de la qualité et des risques. Dans de nombreux contextes académiques ou professionnels, ces informations sont dispersées entre feuilles de calcul, messages et documents, ce qui limite la capacité de décision. Le projet DS2 répond à ce besoin par une application web centralisée de pilotage et d’aide à la décision.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_para(doc, "L’application livrée permet de structurer un projet en phases et tâches, d’affecter des responsables, de planifier les activités, de suivre les coûts réels et la qualité, de tracer les risques et les décisions, puis de visualiser des indicateurs consolidés dans des tableaux de bord.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    add_heading(doc, '1.2 Problématique', 2)
    add_para(doc, "Comment fournir à un chef de projet et aux parties prenantes un outil unique, fiable et traçable permettant de suivre l’exécution d’un projet, d’anticiper les dérives (retards, dépassements de budget, défauts qualité, risques) et de prendre des décisions fondées sur des indicateurs calculés à partir de données réelles ?", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    add_heading(doc, '1.3 Idée générale et objectifs', 2)
    add_para(doc, "L’idée générale du DS2 est de proposer un tableau de bord de conduite de projet orienté décision. Les objectifs principaux sont :", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_bullets(doc, [
        "Centraliser les informations de projet (phases, tâches, responsables, dépendances, coûts, qualité, risques, décisions).",
        "Fournir une planification exploitable via un diagramme de Gantt et un réseau PERT/CPM.",
        "Calculer des indicateurs de pilotage (avancement, retards, écart de coût, consommation budget, taux de qualité).",
        "Aider la prise de décision par des alertes et recommandations traçables.",
        "Garantir la sécurité d’accès par authentification, rôles et contrôle serveur.",
        "Produire des preuves vérifiables (tests automatisés, captures réelles, rapport technique)."
    ])

    add_heading(doc, '1.4 Résultats attendus', 2)
    add_bullets(doc, [
        "Une application web fonctionnelle permettant de piloter plusieurs projets.",
        "Des vues de planification Gantt et PERT cohérentes.",
        "Des indicateurs calculés automatiquement et expliqués.",
        "Un journal d’activité et des décisions traçables.",
        "Une base de données relationnelle persistante et migrée.",
        "Une suite de tests automatisés exécutée avec succès et des captures réelles."
    ])

    add_heading(doc, '1.5 Exigences fonctionnelles', 2)
    add_table(doc, ['Domaine', 'Exigences fonctionnelles'], [
        ['Authentification', 'Connexion, déconnexion, session active, récupération du profil connecté, protection CSRF.'],
        ['Utilisateurs', 'Création, consultation, modification, activation/désactivation des comptes ; attribution des rôles.'],
        ['Projets', 'Créer, consulter, modifier, archiver/restaurer un projet ; rechercher/filtrer ; gérer les membres et rôles projet.'],
        ['Phases et tâches', 'Créer des phases ordonnées ; créer/modifier/supprimer des tâches avec dates, statut, priorité, avancement, coûts, livrables.'],
        ['Dépendances', 'Définir des dépendances FS/SS/FF/SF avec décalage ; empêcher les cycles.'],
        ['Planification', 'Afficher Gantt et PERT ; calculer marges, chemin critique, dates au plus tôt/tard.'],
        ['Suivi', 'Saisir dépenses, contrôles qualité, risques et décisions ; consulter l’historique.'],
        ['Tableau de bord', 'Afficher KPI, alertes, recommandations, triangle coûts/délais/qualité, synthèse projet.'],
    ])

    add_heading(doc, '1.6 Exigences non fonctionnelles', 2)
    add_table(doc, ['Catégorie', 'Exigence'], [
        ['Sécurité', 'RBAC côté serveur, sessions HttpOnly, CSRF sur requêtes mutantes, mots de passe hachés, validation des entrées.'],
        ['Fiabilité', 'Contraintes d’intégrité en base, migrations versionnées, calculs déterministes, valeurs inconnues non inventées.'],
        ['Ergonomie', 'Interface en français, navigation claire, responsive, messages explicites, formulaire utilisable au clavier.'],
        ['Maintenabilité', 'Architecture modulaire (routes/services/modèles), code lisible, tests automatisés.'],
        ['Traçabilité', 'Journal d’audit, décisions documentées, preuves de tests et captures.'],
        ['Performance', 'Calculs côté serveur et rendu frontend léger adapté au périmètre académique.'],
    ])

    add_heading(doc, '1.7 Acteurs et rôles', 2)
    add_table(doc, ['Acteur', 'Responsabilités principales'], [
        ['Administrateur', 'Gère les comptes et rôles globaux ; dispose d’un accès complet ; supervise l’ensemble des projets.'],
        ['Chef de projet', 'Crée et pilote les projets ; structure phases/tâches ; gère membres, dépendances, coûts, décisions.'],
        ['Membre d’équipe', 'Consulte les projets autorisés ; met à jour l’avancement des tâches affectées ; saisit qualité/risques selon droits.'],
        ['Lecteur / MOA', 'Consulte les projets, indicateurs, planning et journal sans modification de gestion.'],
    ])

    add_heading(doc, '1.8 Choix technologiques et justifications', 2)
    add_table(doc, ['Technologie', 'Justification'], [
        ['HTML / CSS / JavaScript (ES modules)', 'Pile frontend imposée ; permet une interface légère, maîtrisée, sans dépendance framework.'],
        ['Python Flask', 'Backend imposé ; framework clair pour API REST, sessions, blueprints et services métier.'],
        ['PostgreSQL', 'SGBD relationnel robuste, adapté aux contraintes d’intégrité et aux requêtes de pilotage.'],
        ['SQLAlchemy / Alembic', 'ORM et migrations versionnées pour un schéma maintenable et reproductible.'],
        ['pytest', 'Tests automatisés fiables, intégrés au workflow de validation.'],
        ['Chart.js local / SVG', 'Visualisation simple des indicateurs et éléments graphiques sans dépendance CDN.'],
    ])

    add_heading(doc, '1.9 Architecture générale', 2)
    add_para(doc, "L’application suit une architecture web en trois couches : interface frontend, API backend Flask, base PostgreSQL. Le frontend consomme l’API JSON via des requêtes authentifiées par session. Le backend applique les validations, les règles métier, les contrôles d’accès et les calculs de planification/indicateurs.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/06-architecture-globale.png', "Architecture globale de l’application DS2.", width_cm=16.5, max_height_cm=10.5)

    add_heading(doc, '1.10 Base de données et sécurité', 2)
    add_para(doc, "Le modèle relationnel couvre les utilisateurs, rôles, projets, membres, phases, tâches, dépendances, affectations, coûts, contrôles qualité, risques, décisions et journaux d’audit. Les clés primaires sont des UUID. Les contraintes de clés étrangères, d’unicité et de vérification garantissent l’intégrité.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_para(doc, "La sécurité repose sur des mots de passe hachés, des sessions Flask (cookie HttpOnly, SameSite), une protection CSRF par jeton pour les requêtes mutantes, et un contrôle d’accès systématique côté serveur selon le rôle global et le rôle projet.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_para(doc, "Conclusion du chapitre : le projet DS2 est cadré comme un outil de pilotage complet, sécurisé et vérifiable, répondant à une problématique réelle de suivi et de décision.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_page_break(doc)

    # CHAPTER 2
    add_heading(doc, 'CHAPITRE 2 — Étude et conception', 1)
    add_para(doc, "Ce chapitre détaille la conception fonctionnelle et technique de DS2. Les diagrammes UML et de planification traduisent les besoins du cahier des charges en une architecture cohérente et implémentable.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    add_heading(doc, '2.1 Architecture applicative', 2)
    add_para(doc, "L’architecture globale sépare la présentation (frontend), la logique métier (services Flask) et la persistance (PostgreSQL). Cette séparation facilite la maintenance, les tests et l’évolution.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/06-architecture-globale.png', "Vue d’architecture globale (composants frontend, backend, base de données).", width_cm=16.5, max_height_cm=10.5)

    add_heading(doc, '2.2 Diagramme global des cas d’utilisation', 2)
    add_para(doc, "Le diagramme global identifie les acteurs principaux et les grandes fonctionnalités du système : authentification, consultation, gestion des projets, planification, suivi et administration.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/01-use-case-global.png', "Diagramme global des cas d’utilisation.", width_cm=16.5, max_height_cm=11)

    add_heading(doc, '2.3 Diagramme détaillé des cas d’utilisation', 2)
    add_para(doc, "Le diagramme détaillé précise les cas liés au pilotage d’un projet : structuration phases/tâches, dépendances, affectations, suivi des coûts/qualité/risques, décisions et consultation des indicateurs de planification.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/02-use-case-detaille.png', "Diagramme détaillé des cas d’utilisation (pilotage de projet).", width_cm=16.5, max_height_cm=11)

    add_heading(doc, '2.4 Diagramme de séquence', 2)
    add_para(doc, "Le diagramme de séquence illustre un scénario nominal de mise à jour d’avancement. Il montre l’interaction entre l’utilisateur, le frontend, l’API Flask, les services de permissions/métriques et la base PostgreSQL, y compris le contrôle d’accès et le recalcul des indicateurs.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/03-sequence.png', "Diagramme de séquence : mise à jour d’avancement et recalcul des indicateurs.", width_cm=16.5, max_height_cm=11)

    add_heading(doc, '2.5 Conception de la base de données', 2)
    add_para(doc, "La conception de la base de données suit un modèle relationnel normalisé adapté au pilotage de projet. Les tables principales sont reliées par des clés étrangères avec suppression en cascade lorsque cela est pertinent.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_table(doc, ['Table', 'Description'], [
        ['users, roles, user_roles', 'Gestion des comptes, rôles globaux et habilitations.'],
        ['projects', 'Informations projet : nom, objectif, dates, budget, statut, propriétaire.'],
        ['project_members', 'Association utilisateur-projet avec rôle projet.'],
        ['phases', 'Découpage du projet en phases ordonnées.'],
        ['tasks', 'Tâches planifiées/réalisées avec avancement, coût, statut, blocage.'],
        ['task_dependencies', 'Dépendances entre tâches (type FS/SS/FF/SF, lag).'],
        ['task_assignments', 'Affectation des utilisateurs aux tâches.'],
        ['cost_entries', 'Dépenses réelles saisies et rattachées au projet/tâche.'],
        ['quality_checks', 'Contrôles qualité (réussi/échoué/en attente).'],
        ['risks', 'Risques avec probabilité, impact, mitigation, propriétaire.'],
        ['decisions', 'Décisions tracées avec contexte, justification et action.'],
        ['audit_logs', 'Journal des actions réalisées dans le système.'],
    ])

    add_heading(doc, '2.6 Diagramme de Gantt', 2)
    add_para(doc, "Le diagramme de Gantt représente la planification temporelle du projet de référence. Il permet de visualiser les phases, les tâches, les durées, l’enchaînement et l’état d’avancement.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/04-gantt.png', "Diagramme de Gantt du projet de référence (phases, tâches, durées et jalons).", width_cm=16.5, max_height_cm=10)

    add_heading(doc, '2.7 Diagramme PERT', 2)
    add_para(doc, "Le diagramme PERT modélise le réseau des dépendances entre tâches. Il sert de base au calcul CPM : dates au plus tôt/tard, marges et chemin critique. Les tâches critiques (marge nulle) conditionnent la durée totale du projet.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'Conception/05-pert.png', "Diagramme PERT/CPM du projet de référence (dépendances, marges, chemin critique).", width_cm=16.5, max_height_cm=10.5)

    add_heading(doc, '2.8 Comparaison entre le diagramme de Gantt et le diagramme PERT', 2)
    add_para(doc, "Le Gantt et le PERT s’appuient sur le même périmètre de tâches et de dépendances, mais ils répondent à des besoins de pilotage différents.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_table(doc, ['Critère', 'Diagramme de Gantt', 'Diagramme PERT'], [
        ['Objectif principal', 'Visualiser le planning dans le temps et suivre l’exécution.', 'Analyser les dépendances logiques et calculer les contraintes de délai.'],
        ['Représentation', 'Barres horizontales sur un calendrier, jalons, progression.', 'Réseau de nœuds reliés par des arcs de dépendance.'],
        ['Dépendances', 'Visibles, mais moins adaptées à l’analyse de calcul.', 'Centrales : FS/SS/FF/SF et décalages utilisés pour le calcul.'],
        ['Planification / dates', 'Dates planifiées/réelles ou dérivées sur l’axe temporel.', 'Dates au plus tôt (ES/EF) et au plus tard (LS/LF).'],
        ['Chemin critique', 'Peut être mis en évidence à partir du calcul.', 'Résultat principal du CPM : tâches de marge nulle.'],
        ['Marges', 'Peu visibles directement.', 'Marge totale calculée par tâche (LS-ES).'],
        ['Avantages', 'Lecture rapide, communication, suivi d’avancement.', 'Aide à l’arbitrage, identification des tâches non compressibles.'],
        ['Cas d’usage', 'Réunions de suivi, pilotage quotidien, reporting.', 'Analyse d’impact des retards, optimisation du planning.'],
        ['Complémentarité', 'Répond à « quand ? » et « où en est-on ? ».', 'Répond à « qu’est-ce qui conditionne la fin du projet ? ».'],
    ])
    add_para(doc, "Conclusion : dans DS2, le PERT fournit la logique de calcul (dépendances, marges, chemin critique) tandis que le Gantt fournit la représentation opérationnelle temporelle. Utilisés ensemble, ils permettent de comprendre à la fois l’état d’avancement et l’impact réel d’un retard sur la date finale.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_para(doc, "Conclusion du chapitre : la conception retenue couvre les vues fonctionnelles, structurelles et dynamiques nécessaires à une implémentation cohérente et vérifiable.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_page_break(doc)

    # CHAPTER 3
    add_heading(doc, 'CHAPITRE 3 — Réalisation, implémentation et tests', 1)
    add_para(doc, "Ce chapitre décrit l’environnement de développement, l’implémentation réalisée, les fonctionnalités livrées et les vérifications effectuées. Les constats présentés s’appuient sur l’application exécutée, les captures réelles et les tests automatisés.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    add_heading(doc, '3.1 Environnement de développement', 2)
    add_table(doc, ['Élément', 'Détail'], [
        ['Système', 'Windows (environnement de développement local).'],
        ['Backend', 'Python / Flask, SQLAlchemy, Flask-Migrate (Alembic).'],
        ['Frontend', 'HTML, CSS, JavaScript ES modules.'],
        ['Base de données', 'PostgreSQL (instance locale, bases ds2 et ds2_test).'],
        ['Tests', 'pytest (tests API/intégration), navigateur Edge headless pour captures réelles.'],
        ['Outils', 'VS Code / OpenCode, PlantUML, scripts Python.'],
    ])

    add_heading(doc, '3.2 Implémentation frontend', 2)
    add_para(doc, "Le frontend est organisé en pages HTML et modules JavaScript. Le module `api.js` centralise les appels API (session + CSRF), `layout.js` gère le shell applicatif, et des vues spécialisées gèrent le tableau de bord, les projets, les tâches, la planification, le suivi et l’administration.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/01-login-page.png', "Page de connexion (interface d’authentification).", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/03-dashboard-admin.png', "Tableau de bord global : KPI, portefeuille, alertes et triangle coûts/délais/qualité.", width_cm=16.5, max_height_cm=9.5)

    add_heading(doc, '3.3 Implémentation backend et base de données', 2)
    add_para(doc, "Le backend expose une API REST versionnée sous `/api/v1`. Les routes sont organisées par domaine (authentification, utilisateurs, projets, tâches, suivi, dashboard). Les services encapsulent les règles métier (permissions, planning CPM/PERT, métriques, audit). La persistance est assurée par PostgreSQL via SQLAlchemy, avec migration initiale Alembic.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_bullets(doc, [
        "Validation des entrées et réponses JSON structurées.",
        "Gestion centralisée des erreurs API.",
        "Migrations versionnées (`alembic upgrade`).",
        "Jeu de démonstration reproductible (`flask --app run.py seed`)."
    ])

    add_heading(doc, '3.4 Authentification, autorisation et sécurité', 2)
    add_para(doc, "L’authentification repose sur des sessions serveur. Les requêtes mutantes exigent un jeton CSRF. Les permissions sont contrôlées côté serveur selon le rôle global et le rôle projet. La mise à jour d’avancement d’une tâche est limitée aux responsables autorisés ou aux membres affectés.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/02-login-erreur.png', "Tentative de connexion invalide : message d’erreur affiché, accès refusé.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/21-apres-deconnexion.png', "Après déconnexion : retour à la page de connexion.", width_cm=16.5, max_height_cm=9.5)

    add_heading(doc, '3.5 Gestion des projets, phases et tâches', 2)
    add_para(doc, "Le module projet permet de créer et consulter les projets, puis de structurer le travail en phases et tâches. Chaque tâche peut contenir des dates, un statut, une priorité, un avancement, des coûts et des informations de responsabilité/livrable.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/04-projets-liste.png', "Liste des projets (consultation et accès au détail).", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/05-projet-creation-modal.png', "Formulaire de création de projet (saisie des informations principales).", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/07-projet-synthese.png', "Synthèse d’un projet : indicateurs et état d’avancement.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/08-projet-taches.png', "Onglet Phases et tâches : structure de travail du projet.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/09-tache-detail-modal.png', "Détail d’une tâche : informations de suivi et attributs de planification.", width_cm=16.5, max_height_cm=9.5)

    add_heading(doc, '3.6 Planification Gantt et PERT', 2)
    add_para(doc, "Le planning est calculé par le service de planification. Le Gantt présente les tâches sur l’axe temporel. Le PERT/CPM calcule ES/EF/LS/LF, les marges et le chemin critique à partir des dépendances FS/SS/FF/SF et des décalages. Les tâches sans durée sont exclues du calcul et signalées.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/10-projet-gantt.png', "Vue Gantt du projet (planification temporelle).", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/11-projet-pert.png', "Vue PERT du projet (dépendances, marges et chemin critique).", width_cm=16.5, max_height_cm=9.5)

    add_heading(doc, '3.7 Coûts, qualité, risques et décisions', 2)
    add_para(doc, "Le module de suivi permet d’enregistrer les dépenses réelles, les contrôles qualité, les risques et les décisions. Les coûts réels sont agrégés depuis les entrées de dépenses ; à défaut, un repli sur les coûts réels des tâches est utilisé. Les risques et décisions sont tracés pour appuyer l’arbitrage.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/12-projet-couts-qualite.png', "Onglet Coûts et qualité : suivi budgétaire et contrôles qualité.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/13-cout-modal.png', "Formulaire d’ajout d’une dépense réelle.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/14-projet-risques-decisions.png', "Onglet Risques et décisions : registre de pilotage.", width_cm=16.5, max_height_cm=9.5)

    add_heading(doc, '3.8 Équipe, journal et administration', 2)
    add_para(doc, "L’onglet Équipe affiche les membres du projet et leurs rôles. Le journal conserve les actions importantes pour la traçabilité. L’espace administration permet de gérer les comptes utilisateurs selon les droits administrateur.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/15-projet-equipe.png', "Onglet Équipe : membres associés au projet.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/16-projet-journal.png', "Journal d’activité du projet.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/17-admin-utilisateurs.png', "Administration des utilisateurs.", width_cm=16.5, max_height_cm=9.5)
    add_figure(doc, 'evidence/18-admin-nouvel-utilisateur.png', "Formulaire de création d’un utilisateur.", width_cm=16.5, max_height_cm=9.5)

    add_heading(doc, '3.9 Interface responsive', 2)
    add_para(doc, "L’interface a été vérifiée en affichage mobile (viewport réduit) afin de confirmer l’adaptation de la mise en page sur écran étroit.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_figure(doc, 'evidence/19-mobile-dashboard.png', "Vue mobile du tableau de bord (responsive).", width_cm=8.5, max_height_cm=14)

    add_heading(doc, '3.10 Tests automatisés', 2)
    add_para(doc, "Les tests automatisés ont été exécutés avec pytest sur une base PostgreSQL dédiée (`ds2_test`). Le schéma est recréé par Alembic en début de session de test. Résultat documenté : 89 tests passés, 0 échec (12/12/2026). La sortie brute est conservée dans `evidence/test-results-raw.txt`.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_table(doc, ['Suite / domaine', 'Type', 'Résultat attendu', 'Résultat obtenu', 'Statut', 'Preuve'], [
        ['Authentification (test_auth.py)', 'Automatisé pytest', 'Connexion/CSRF/session/comptes désactivés gérés correctement', '89 tests globaux passés incluant auth', 'PASS', 'evidence/test-results-raw.txt'],
        ['Projets (test_projects.py)', 'Automatisé pytest', 'CRUD projet, validation, archivage, membres conformes', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Permissions/IDOR (test_permissions.py)', 'Automatisé pytest', 'Accès refusé selon rôle/appartenance/affectation', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Tâches/dépendances (test_tasks.py)', 'Automatisé pytest', 'Règles métier, statuts, dépendances, affectations valides', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Planning (test_schedule.py)', 'Automatisé pytest', 'CPM/PERT/Gantt cohérents, marges/chemin critique corrects', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Métriques (test_metrics.py)', 'Automatisé pytest', 'KPI, alertes, synthèse et formules corrects', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Suivi (test_tracking.py)', 'Automatisé pytest', 'Coûts/qualité/risques/décisions/journal fonctionnels', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Utilisateurs (test_users.py)', 'Automatisé pytest', 'Gestion comptes/rôles/statuts sécurisée', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
        ['Migrations (test_migrations.py)', 'Automatisé pytest', 'Schéma Alembic à jour, tables/contraintes présentes', 'Cas passés', 'PASS', 'evidence/test-results-raw.txt'],
    ])

    add_heading(doc, '3.11 Vérifications fonctionnelles par navigateur', 2)
    add_para(doc, "Des vérifications fonctionnelles ont été réalisées sur l’application réelle en exécution. Les captures ci-dessous constituent les preuves visuelles. Les fonctionnalités non couvertes par une capture dédiée sont signalées comme couvertes par tests automatisés ou vérification antérieure documentée.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    add_table(doc, ['Fonctionnalité', 'Scénario', 'Résultat attendu', 'Résultat obtenu', 'Statut', 'Preuve'], [
        ['Connexion', 'Ouvrir la page login', 'Formulaire affiché', 'Formulaire affiché', 'PASS', 'Figure 8'],
        ['Connexion invalide', 'Mauvais mot de passe', 'Erreur affichée', 'Erreur affichée', 'PASS', 'Figure 10'],
        ['Connexion valide', 'Login admin démo', 'Accès dashboard', 'Dashboard affiché', 'PASS', 'Figure 9'],
        ['Dashboard', 'Consulter KPI/alertes', 'Indicateurs affichés', 'Affichés', 'PASS', 'Figure 9'],
        ['Liste projets', 'Ouvrir /projects', 'Liste visible', 'Liste visible', 'PASS', 'Figure 12'],
        ['Création projet', 'Ouvrir formulaire création', 'Modal affichée', 'Modal affichée', 'PASS', 'Figure 13'],
        ['Synthèse projet', 'Ouvrir projet démo', 'Synthèse visible', 'Visible', 'PASS', 'Figure 14'],
        ['Phases/tâches', 'Ouvrir onglet tâches', 'Structure visible', 'Visible', 'PASS', 'Figure 15'],
        ['Détail tâche', 'Ouvrir détail tâche', 'Modal détail visible', 'Visible', 'PASS', 'Figure 16'],
        ['Gantt', 'Ouvrir onglet Gantt', 'Planning visible', 'Visible', 'PASS', 'Figure 17'],
        ['PERT', 'Ouvrir onglet PERT', 'Réseau critique visible', 'Visible', 'PASS', 'Figure 18'],
        ['Coûts/qualité', 'Ouvrir onglet coûts', 'Tableaux visibles', 'Visibles', 'PASS', 'Figure 19'],
        ['Ajout dépense', 'Ouvrir modal dépense', 'Formulaire visible', 'Visible', 'PASS', 'Figure 20'],
        ['Risques/décisions', 'Ouvrir onglet risques', 'Registre visible', 'Visible', 'PASS', 'Figure 21'],
        ['Équipe', 'Ouvrir onglet équipe', 'Membres visibles', 'Visibles', 'PASS', 'Figure 22'],
        ['Journal', 'Ouvrir onglet journal', 'Historique visible', 'Visible', 'PASS', 'Figure 23'],
        ['Administration', 'Ouvrir /admin', 'Liste utilisateurs visible', 'Visible', 'PASS', 'Figure 24'],
        ['Création utilisateur', 'Ouvrir modal utilisateur', 'Formulaire visible', 'Visible', 'PASS', 'Figure 25'],
        ['Responsive mobile', 'Viewport mobile dashboard', 'Affichage adapté', 'Adapté', 'PASS', 'Figure 26'],
        ['Déconnexion', 'Se déconnecter', 'Retour login', 'Retour login', 'PASS', 'Figure 11'],
    ])

    add_heading(doc, '3.12 Résultats et limites', 2)
    add_bullets(doc, [
        "L’application DS2 livrée couvre les fonctionnalités principales du cahier des charges (gestion projet, planning Gantt/PERT, suivi coûts/qualité/risques/décisions, tableaux de bord, sécurité RBAC).",
        "Les 6 diagrammes de conception requis sont présents (PNG + sources PlantUML modifiables).",
        "Les tests automatisés exécutés donnent 89 PASS / 0 FAIL sur base PostgreSQL dédiée.",
        "Les captures réelles documentent les principaux parcours utilisateur sur l’application en exécution.",
        "Limite : le calcul PERT utilise des jours calendaires (pas de calendrier ouvré).",
        "Limite : certaines actions CRUD détaillées (toutes permutations de modification/suppression) sont principalement couvertes par la suite pytest API/intégration et non toutes par capture individuelle."
    ])

    add_para(doc, "Conclusion du chapitre : l’implémentation est fonctionnelle, testée et documentée par des preuves réelles. Les résultats obtenus sont cohérents avec les objectifs du projet DS2.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    # final conclusion
    add_heading(doc, 'Conclusion générale', 1)
    add_para(doc, "Ce projet a permis de concevoir et de réaliser DS2, une application web d’aide à la décision pour la conduite de projet. La solution intègre la structuration des projets, la planification Gantt/PERT, le suivi des coûts, de la qualité, des risques et des décisions, ainsi que des indicateurs consolidés pour le pilotage. L’approche adoptée combine une architecture claire, une base de données relationnelle sécurisée, des contrôles d’accès côté serveur et une validation par tests automatisés et preuves navigateur. Le résultat constitue une base solide, exploitable et extensible pour un contexte académique ou professionnel.", align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    # footer note
    add_para(doc, "Annexes/preuves disponibles dans le dossier projet : evidence/ (captures, résultats pytest), Conception/ (diagrammes PNG + sources .puml), docs/ (architecture, formules).", size=9.5, italic=True, color=RGBColor(0x44,0x44,0x44), align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=8)

    # page numbers
    add_page_number(doc)

    doc.save(str(DOCX))
    print('DOCX saved', DOCX)

def add_page_number(doc):
    for section in doc.sections:
        footer = section.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # clear
        p.clear()
        run = p.add_run('Samer Rayen Ncib — DS2 — Page ')
        set_font(run, size=9, color=RGBColor(0x66,0x66,0x66))
        fldChar1 = OxmlElement('w:fldChar'); fldChar1.set(qn('w:fldCharType'), 'begin')
        instrText = OxmlElement('w:instrText'); instrText.set(qn('xml:space'), 'preserve'); instrText.text = 'PAGE'
        fldChar2 = OxmlElement('w:fldChar'); fldChar2.set(qn('w:fldCharType'), 'end')
        run2 = p.add_run()
        set_font(run2, size=9, color=RGBColor(0x66,0x66,0x66))
        run2._r.append(fldChar1)
        run3 = p.add_run(); run3._r.append(instrText)
        run4 = p.add_run(); run4._r.append(fldChar2)
        run5 = p.add_run(' / ')
        set_font(run5, size=9, color=RGBColor(0x66,0x66,0x66))
        fldChar1b = OxmlElement('w:fldChar'); fldChar1b.set(qn('w:fldCharType'), 'begin')
        instrTextb = OxmlElement('w:instrText'); instrTextb.set(qn('xml:space'), 'preserve'); instrTextb.text = 'NUMPAGES'
        fldChar2b = OxmlElement('w:fldChar'); fldChar2b.set(qn('w:fldCharType'), 'end')
        run6=p.add_run(); run6._r.append(fldChar1b)
        run7=p.add_run(); run7._r.append(instrTextb)
        run8=p.add_run(); run8._r.append(fldChar2b)


def convert_to_pdf(docx_path, pdf_path):
    word = win32com.client.DispatchEx('Word.Application')
    word.Visible = False
    try:
        doc = word.Documents.Open(str(docx_path))
        doc.Repaginate()
        doc.ExportAsFixedFormat(str(pdf_path), ExportFormat=17, OpenAfterExport=False, OptimizeFor=0,
                                Range=0, Item=0, IncludeDocProps=True, KeepIRM=True,
                                CreateBookmarks=0, DocStructureTags=True, BitmapMissingFonts=True,
                                UseISO19005_1=False)
        doc.Close(False)
        print('PDF saved', pdf_path)
    finally:
        word.Quit()

if __name__ == '__main__':
    build()
    convert_to_pdf(DOCX, PDF)
