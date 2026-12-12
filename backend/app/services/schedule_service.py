"""Calculs de planification : Gantt, réseau PERT et chemin critique.

Hypothèses documentées :
- la durée d'une tâche est exprimée en jours calendaires (estimated_duration_days) ;
- une dépendance de type FS/SS/FF/SF s'applique avec son décalage (lag) en jours ;
- l'ancrage calendaire est la date de début du projet, sinon la plus petite date
  de début prévue, sinon aucune date n'est affichée ;
- une tâche sans durée estimée n'est pas planifiable : elle est signalée et exclue
  du réseau, aucun résultat n'est inventé.
"""
from collections import defaultdict, deque
from datetime import date, timedelta

from ..models import TaskDependency


def project_tasks(project):
    tasks = []
    for phase in sorted(project.phases, key=lambda p: (p.sequence_order, p.name)):
        tasks.extend(sorted(phase.tasks, key=lambda t: (t.created_at, t.title)))
    return tasks


def project_dependencies(project, task_ids):
    if not task_ids:
        return []
    deps = (
        TaskDependency.query.filter(
            TaskDependency.predecessor_task_id.in_(task_ids),
            TaskDependency.successor_task_id.in_(task_ids),
        )
        .all()
    )
    return deps


def _topological_order(ids, edges):
    """Tri topologique de Kahn. Retourne (ordre, cycle_detected)."""
    indegree = {task_id: 0 for task_id in ids}
    outgoing = defaultdict(list)
    for edge in edges:
        indegree[edge.successor_task_id] += 1
        outgoing[edge.predecessor_task_id].append(edge.successor_task_id)
    queue = deque(sorted((task_id for task_id, deg in indegree.items() if deg == 0), key=str))
    order = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for successor in outgoing[current]:
            indegree[successor] -= 1
            if indegree[successor] == 0:
                queue.append(successor)
    return order, len(order) != len(ids)


def _forward_constraint(edge, es, ef, duration):
    if edge.dependency_type == "FS":
        return ef[edge.predecessor_task_id] + edge.lag_days
    if edge.dependency_type == "SS":
        return es[edge.predecessor_task_id] + edge.lag_days
    if edge.dependency_type == "FF":
        return ef[edge.predecessor_task_id] + edge.lag_days - duration
    # SF
    return es[edge.predecessor_task_id] + edge.lag_days - duration


def compute_cpm(project):
    tasks = project_tasks(project)
    task_ids = [task.id for task in tasks]
    deps = project_dependencies(project, task_ids)

    durations = {task.id: task.estimated_duration_days for task in tasks}
    missing = [
        {"id": str(task.id), "title": task.title}
        for task in tasks
        if task.estimated_duration_days is None
    ]
    schedulable_ids = [task.id for task in tasks if task.estimated_duration_days is not None]

    result = {
        "computable": False,
        "cycle_detected": False,
        "missing_durations": missing,
        "nodes": [],
        "edges": [],
        "critical_path": [],
        "critical_task_ids": [],
        "project_duration_days": None,
        "anchor_date": None,
        "anchor_source": None,
        "warnings": [],
    }

    if not tasks:
        result["warnings"].append("Le projet ne contient aucune tâche.")
        return result
    if not schedulable_ids:
        result["warnings"].append(
            "Aucune tâche ne possède de durée estimée : le réseau PERT n'est pas calculable."
        )
        return result

    schedulable = set(schedulable_ids)
    edges = [edge for edge in deps if edge.predecessor_task_id in schedulable and edge.successor_task_id in schedulable]
    order, has_cycle = _topological_order(schedulable_ids, edges)
    result["cycle_detected"] = has_cycle
    if has_cycle:
        result["warnings"].append(
            "Un cycle de dépendances a été détecté : le calcul du chemin critique est impossible."
        )
        return result

    es = {task_id: 0 for task_id in schedulable_ids}
    ef = {task_id: durations[task_id] for task_id in schedulable_ids}

    incoming = defaultdict(list)
    outgoing = defaultdict(list)
    for edge in edges:
        incoming[edge.successor_task_id].append(edge)
        outgoing[edge.predecessor_task_id].append(edge)

    for task_id in order:
        for edge in incoming[task_id]:
            candidate = _forward_constraint(edge, es, ef, durations[task_id])
            if candidate > es[task_id]:
                es[task_id] = candidate
        es[task_id] = max(0, es[task_id])
        ef[task_id] = es[task_id] + durations[task_id]

    total_duration = max(ef.values()) if ef else 0

    ls = {task_id: total_duration - durations[task_id] for task_id in schedulable_ids}
    lf = {task_id: total_duration for task_id in schedulable_ids}

    for task_id in reversed(order):
        latest_lf = lf[task_id]
        latest_ls = ls[task_id]
        for edge in outgoing[task_id]:
            successor = edge.successor_task_id
            if edge.dependency_type == "FS":
                latest_lf = min(latest_lf, ls[successor] - edge.lag_days)
            elif edge.dependency_type == "SS":
                latest_ls = min(latest_ls, ls[successor] - edge.lag_days)
            elif edge.dependency_type == "FF":
                latest_lf = min(latest_lf, lf[successor] - edge.lag_days)
            else:  # SF
                latest_ls = min(latest_ls, lf[successor] - edge.lag_days)
        latest_lf = min(latest_lf, latest_ls + durations[task_id])
        latest_ls = latest_lf - durations[task_id]
        lf[task_id] = latest_lf
        ls[task_id] = latest_ls

    anchor, anchor_source = _anchor_date(project, tasks)
    critical_ids = []
    nodes = []
    for task in tasks:
        if task.id not in schedulable:
            nodes.append(
                {
                    "id": str(task.id),
                    "title": task.title,
                    "phase_id": str(task.phase_id),
                    "phase_name": task.phase.name if task.phase else None,
                    "duration": None,
                    "es": None,
                    "ef": None,
                    "ls": None,
                    "lf": None,
                    "total_float": None,
                    "critical": False,
                    "schedulable": False,
                    "status": task.status,
                    "progress": float(task.progress) if task.progress is not None else None,
                }
            )
            continue
        total_float = ls[task.id] - es[task.id]
        is_critical = total_float <= 0.000001
        if is_critical:
            critical_ids.append(task.id)
        nodes.append(
            {
                "id": str(task.id),
                "title": task.title,
                "phase_id": str(task.phase_id),
                "phase_name": task.phase.name if task.phase else None,
                "duration": durations[task.id],
                "es": es[task.id],
                "ef": ef[task.id],
                "ls": ls[task.id],
                "lf": lf[task.id],
                "total_float": total_float,
                "critical": is_critical,
                "schedulable": True,
                "status": task.status,
                "progress": float(task.progress) if task.progress is not None else None,
                "early_start_date": _offset_date(anchor, es[task.id]),
                "early_finish_date": _offset_date(anchor, ef[task.id]),
                "late_start_date": _offset_date(anchor, ls[task.id]),
                "late_finish_date": _offset_date(anchor, lf[task.id]),
            }
        )

    critical_path = _critical_path(order, edges, es, ef, set(critical_ids))
    result.update(
        {
            "computable": not missing,
            "nodes": nodes,
            "edges": [edge.to_dict() for edge in edges],
            "critical_path": [str(task_id) for task_id in critical_path],
            "critical_task_ids": [str(task_id) for task_id in critical_ids],
            "project_duration_days": total_duration,
            "anchor_date": anchor.isoformat() if anchor else None,
            "anchor_source": anchor_source,
            "project_end_date": _offset_date(anchor, total_duration),
        }
    )
    if missing:
        result["warnings"].append(
            f"{len(missing)} tâche(s) sans durée estimée : exclue(s) du calcul, résultat partiel."
        )
    return result


def _anchor_date(project, tasks):
    if project.start_date:
        return project.start_date, "project_start_date"
    planned_starts = [task.planned_start for task in tasks if task.planned_start]
    if planned_starts:
        return min(planned_starts), "earliest_planned_start"
    return None, None


def _offset_date(anchor, days):
    if anchor is None:
        return None
    return (anchor + timedelta(days=int(days))).isoformat()


def _critical_path(order, edges, es, ef, critical_ids):
    """Extrait une chaîne critique représentative."""
    if not critical_ids:
        return []
    incoming_critical = defaultdict(list)
    for edge in edges:
        if edge.predecessor_task_id in critical_ids and edge.successor_task_id in critical_ids:
            incoming_critical[edge.successor_task_id].append(edge.predecessor_task_id)
    starts = [task_id for task_id in critical_ids if not incoming_critical[task_id]]
    current = min(starts, key=lambda t: es[t]) if starts else min(critical_ids, key=lambda t: es[t])
    path = [current]
    outgoing = defaultdict(list)
    for edge in edges:
        if edge.predecessor_task_id in critical_ids and edge.successor_task_id in critical_ids:
            outgoing[edge.predecessor_task_id].append(edge.successor_task_id)
    while outgoing[current]:
        current = min(outgoing[current], key=lambda t: es[t])
        if current in path:
            break
        path.append(current)
    return path


def build_gantt(project):
    cpm = compute_cpm(project)
    tasks = project_tasks(project)
    anchor, anchor_source = _anchor_date(project, tasks)
    node_by_id = {node["id"]: node for node in cpm["nodes"]}
    critical = set(cpm["critical_task_ids"])

    rows = []
    for task in tasks:
        node = node_by_id.get(str(task.id), {})
        start = task.planned_start
        end = task.planned_end
        derived = False
        if start is None and node.get("early_start_date"):
            start = date.fromisoformat(node["early_start_date"])
            derived = True
        if end is None and node.get("early_finish_date"):
            end = date.fromisoformat(node["early_finish_date"])
            derived = True
        if start is None and end is not None and task.estimated_duration_days is not None:
            start = end - timedelta(days=task.estimated_duration_days)
            derived = True
        if end is None and start is not None and task.estimated_duration_days is not None:
            end = start + timedelta(days=task.estimated_duration_days)
            derived = True
        rows.append(
            {
                "id": str(task.id),
                "title": task.title,
                "phase_id": str(task.phase_id),
                "phase_name": task.phase.name if task.phase else None,
                "start": start.isoformat() if start else None,
                "end": end.isoformat() if end else None,
                "planned_start": task.planned_start.isoformat() if task.planned_start else None,
                "planned_end": task.planned_end.isoformat() if task.planned_end else None,
                "progress": float(task.progress) if task.progress is not None else 0,
                "status": task.status,
                "priority": task.priority,
                "critical": str(task.id) in critical,
                "derived_dates": derived,
                "assignees": [a.user.full_name for a in task.assignments if a.user],
            }
        )

    dated_rows = [row for row in rows if row["start"] and row["end"]]
    if dated_rows:
        range_start = min(date.fromisoformat(row["start"]) for row in dated_rows)
        range_end = max(date.fromisoformat(row["end"]) for row in dated_rows)
    elif anchor:
        range_start = anchor
        range_end = anchor + timedelta(days=cpm["project_duration_days"] or 0)
    else:
        range_start = range_end = None

    return {
        "generated_at": date.today().isoformat(),
        "anchor_date": anchor.isoformat() if anchor else None,
        "anchor_source": anchor_source,
        "range_start": range_start.isoformat() if range_start else None,
        "range_end": range_end.isoformat() if range_end else None,
        "rows": rows,
        "dependencies": [edge.to_dict() for edge in project_dependencies(project, [t.id for t in tasks])],
        "critical_task_ids": cpm["critical_task_ids"],
        "cpm_computable": cpm["computable"],
        "warnings": cpm["warnings"],
        "assumptions": [
            "Les dates prévues saisies sont prioritaires ; à défaut, les dates sont calculées depuis la date de début du projet et les durées.",
            "Jour calendaire utilisé (pas de calendrier ouvré).",
        ],
    }


def would_create_cycle(predecessor_id, successor_id, edges, task_ids):
    """Vrai si ajouter pred -> succ crée un cycle (chemin succ -> ... -> pred)."""
    adjacency = defaultdict(list)
    for edge in edges:
        adjacency[edge.predecessor_task_id].append(edge.successor_task_id)
    visited = set()
    stack = [successor_id]
    while stack:
        current = stack.pop()
        if current == predecessor_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        stack.extend(adjacency.get(current, []))
    return False
