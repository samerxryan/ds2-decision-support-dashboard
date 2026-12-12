"""Gantt, réseau PERT, chemin critique et hypothèses de calcul."""
from support import add_dependency, create_phase, create_project, create_task, iso


def _project(chef, name="Projet planning"):
    project = create_project(chef, name, start_date=iso(0), end_date=iso(90))
    phase = create_phase(chef, project["id"])
    return project, phase


def _task(chef, phase, title, duration, start=None, end=None):
    return create_task(
        chef,
        phase["id"],
        title,
        estimated_duration_days=duration,
        planned_start=start,
        planned_end=end,
    )


def _pert(client, project_id):
    response = client.get(f"/projects/{project_id}/schedule/pert")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def test_sequential_chain_is_entirely_critical(chef):
    project, phase = _project(chef)
    a = _task(chef, phase, "A", 3)
    b = _task(chef, phase, "B", 2)
    c = _task(chef, phase, "C", 1)
    add_dependency(chef, b["id"], a["id"])
    add_dependency(chef, c["id"], b["id"])

    pert = _pert(chef, project["id"])
    nodes = {node["id"]: node for node in pert["nodes"]}
    assert pert["computable"] is True
    assert pert["project_duration_days"] == 6
    assert pert["critical_path"] == [a["id"], b["id"], c["id"]]
    assert nodes[a["id"]]["es"] == 0 and nodes[a["id"]]["ef"] == 3
    assert nodes[b["id"]]["es"] == 3 and nodes[b["id"]]["ef"] == 5
    assert nodes[c["id"]]["es"] == 5 and nodes[c["id"]]["ef"] == 6
    assert all(node["total_float"] == 0 for node in pert["nodes"])
    assert pert["anchor_source"] == "project_start_date"
    assert pert["project_end_date"] == iso(6)


def test_parallel_branch_receives_float(chef):
    project, phase = _project(chef)
    a = _task(chef, phase, "A", 3)
    b = _task(chef, phase, "B", 1)
    c = _task(chef, phase, "C", 2)
    add_dependency(chef, c["id"], a["id"])

    pert = _pert(chef, project["id"])
    nodes = {node["id"]: node for node in pert["nodes"]}
    assert pert["project_duration_days"] == 5
    assert nodes[b["id"]]["total_float"] == 4
    assert nodes[b["id"]]["critical"] is False
    assert nodes[a["id"]]["critical"] is True
    assert nodes[c["id"]]["critical"] is True
    assert set(pert["critical_task_ids"]) == {a["id"], c["id"]}


def test_ss_and_ff_constraints_shift_the_schedule(chef):
    project, phase = _project(chef, "Projet contraintes")
    a = _task(chef, phase, "A", 4)
    b = _task(chef, phase, "B", 2)
    add_dependency(chef, b["id"], a["id"], "SS", 1)

    pert = _pert(chef, project["id"])
    nodes = {node["id"]: node for node in pert["nodes"]}
    assert nodes[b["id"]]["es"] == 1
    assert nodes[b["id"]]["ef"] == 3
    assert pert["project_duration_days"] == 4

    other_project, other_phase = _project(chef, "Projet FF")
    first = _task(chef, other_phase, "Première", 4)
    second = _task(chef, other_phase, "Seconde", 2)
    add_dependency(chef, second["id"], first["id"], "FF", 0)
    ff = _pert(chef, other_project["id"])
    ff_nodes = {node["id"]: node for node in ff["nodes"]}
    assert ff_nodes[second["id"]]["es"] == 2
    assert ff_nodes[second["id"]]["ef"] == 4
    assert ff["project_duration_days"] == 4


def test_lag_delays_the_successor(chef):
    project, phase = _project(chef, "Projet décalage")
    a = _task(chef, phase, "A", 2)
    b = _task(chef, phase, "B", 2)
    add_dependency(chef, b["id"], a["id"], "FS", 3)

    pert = _pert(chef, project["id"])
    nodes = {node["id"]: node for node in pert["nodes"]}
    assert nodes[b["id"]]["es"] == 5
    assert pert["project_duration_days"] == 7


def test_task_without_duration_makes_result_partial(chef):
    project, phase = _project(chef, "Projet incomplet")
    valid = _task(chef, phase, "Planifiable", 3)
    create_task(
        chef,
        phase["id"],
        "Sans durée",
        estimated_duration_days=None,
        planned_start=None,
        planned_end=None,
    )

    pert = _pert(chef, project["id"])
    assert pert["computable"] is False
    assert len(pert["missing_durations"]) == 1
    assert pert["missing_durations"][0]["title"] == "Sans durée"
    assert pert["warnings"]
    no_duration = next(node for node in pert["nodes"] if node["id"] not in {valid["id"]})
    assert no_duration["schedulable"] is False
    assert no_duration["es"] is None


def test_project_without_tasks_is_not_computable(chef):
    project, _phase = _project(chef, "Projet sans tâche")
    pert = _pert(chef, project["id"])
    assert pert["computable"] is False
    assert pert["project_duration_days"] is None
    assert pert["warnings"]


def test_anchor_falls_back_to_earliest_planned_start(chef):
    project = create_project(chef, "Projet sans date", start_date=None, end_date=None)
    phase = create_phase(chef, project["id"])
    _task(chef, phase, "Tâche", 2, start=iso(5), end=iso(7))

    pert = _pert(chef, project["id"])
    assert pert["anchor_source"] == "earliest_planned_start"
    assert pert["anchor_date"] == iso(5)
    assert pert["project_end_date"] == iso(7)


def test_gantt_prefers_planned_dates_then_derives(chef):
    project, phase = _project(chef, "Projet Gantt")
    planned = _task(chef, phase, "Datée", 3, start=iso(1), end=iso(4))
    derived = _task(chef, phase, "Dérivée", 4)

    gantt = chef.get(f"/projects/{project['id']}/schedule/gantt").get_json()
    rows = {row["id"]: row for row in gantt["rows"]}
    assert rows[planned["id"]]["start"] == iso(1)
    assert rows[planned["id"]]["end"] == iso(4)
    assert rows[planned["id"]]["derived_dates"] is False
    assert rows[derived["id"]]["derived_dates"] is True
    assert rows[derived["id"]]["start"] == iso(0)
    assert rows[derived["id"]]["end"] == iso(4)
    assert gantt["range_start"] == iso(0)
    assert gantt["range_end"] == iso(4)
    assert gantt["cpm_computable"] is True
    assert gantt["assumptions"]


def test_gantt_exposes_dependencies_and_assignees(chef, membre, baseline):
    from support import add_member, assign

    project, phase = _project(chef, "Projet Gantt complet")
    a = _task(chef, phase, "A", 2)
    b = _task(chef, phase, "B", 2)
    add_dependency(chef, b["id"], a["id"])
    add_member(chef, project["id"], baseline["membre"]["id"])
    assign(chef, b["id"], baseline["membre"]["id"], 50)

    gantt = chef.get(f"/projects/{project['id']}/schedule/gantt").get_json()
    assert len(gantt["dependencies"]) == 1
    row = next(item for item in gantt["rows"] if item["id"] == b["id"])
    assert row["assignees"] == ["Membre Test"]
    assert set(gantt["critical_task_ids"]) == {a["id"], b["id"]}


def test_schedule_endpoints_are_protected(chef, outsider):
    project, _phase = _project(chef, "Projet protégé")
    assert outsider.get(f"/projects/{project['id']}/schedule/pert").status_code == 403
    assert outsider.get(f"/projects/{project['id']}/schedule/gantt").status_code == 403
