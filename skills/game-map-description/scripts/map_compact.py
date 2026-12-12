"""Bounded compact axis ranks and portal-aware block packing, without routing."""
from __future__ import annotations

from collections import Counter
import math

import networkx as nx

from map_description import DEFAULT_DIRECTIONS

MAX_SEPARATIONS = 256
MAX_TRANSLATIONS = 64


def axis_model(members, required, axis):
    union = nx.utils.UnionFind(members)
    for _, a, b, dx, dy in required:
        if (dx, dy)[axis] == 0:
            union.union(a, b)
    groups = {}
    for room in members:
        groups.setdefault(union[room], []).append(room)
    canonical = {room: min(group) for group in groups.values() for room in group}
    dag = nx.DiGraph()
    dag.add_nodes_from(sorted(set(canonical.values())))
    for index, a, b, dx, dy in required:
        delta = (dx, dy)[axis]
        if delta:
            source, target = (a, b) if delta > 0 else (b, a)
            dag.add_edge(canonical[source], canonical[target], source_exit=index)
    if not nx.is_directed_acyclic_graph(dag):
        witness = [(a, b, dag[a][b]['source_exit']) for a, b in nx.find_cycle(dag)]
        raise ValueError(f"contradictory {'x' if axis == 0 else 'y'} constraints; (class, class, exit index) witness: {witness}")
    return canonical, dag


def axis_ranks(dag, ordinal=False):
    order = list(nx.lexicographical_topological_sort(dag))
    ranks = {}
    for index, group in enumerate(order):
        ranks[group] = index if ordinal else max((ranks[p] + 1 for p in dag.predecessors(group)), default=0)
    return ranks


def coordinates(models, ordinal=False):
    ranks = [axis_ranks(dag, ordinal) for _, dag in models]
    return {room: tuple(ranks[axis][models[axis][0][room]] for axis in (0, 1)) for room in models[0][0]}


def extent(points):
    xs, ys = zip(*points.values())
    return min(xs), min(ys), max(xs), max(ys)


def collisions(points):
    by_position = {}
    for room in sorted(points):
        by_position.setdefault(points[room], []).append(room)
    return [(a, b) for group in by_position.values() for i, a in enumerate(group) for b in group[i + 1:]]


def local_score(points, required):
    x0, y0, x1, y1 = extent(points)
    width, height = x1 - x0 + 1, y1 - y0 + 1
    length = sum(abs(points[a][0] - points[b][0]) + abs(points[a][1] - points[b][1]) for _, a, b, _, _ in required)
    return len(collisions(points)), width * height, length, width + height


def compact_block(members, required, remaining):
    models = [axis_model(members, required, axis) for axis in (0, 1)]
    identities = [(models[0][0][room], models[1][0][room]) for room in members]
    if len(set(identities)) != len(identities):
        raise ValueError(f"compass equalities force a room collision in component {members}")
    points = coordinates(models)
    initial = local_score(points, required)
    separations = []
    trials = 0
    while collisions(points) and len(separations) < remaining:
        a, b = collisions(points)[0]
        candidates = []
        for axis in (0, 1):
            canonical, dag = models[axis]
            for left, right in ((a, b), (b, a)):
                source, target = canonical[left], canonical[right]
                if source == target or nx.has_path(dag, target, source):
                    continue
                trial_dag = dag.copy()
                trial_dag.add_edge(source, target)
                trial_models = models.copy()
                trial_models[axis] = (canonical, trial_dag)
                trial_points = coordinates(trial_models)
                trials += 1
                candidates.append((local_score(trial_points, required) + (axis, left, right), trial_models, trial_points, [axis, left, right]))
        if not candidates:
            raise ValueError('compact collision has no acyclic separating inequality')
        _, models, points, separation = min(candidates, key=lambda item: item[0])
        separations.append(separation)
    fallback = bool(collisions(points))
    if fallback:
        # Unique ranks separate all distinct equality-class pairs without changing truth.
        points = coordinates(models, ordinal=True)
    return points, {'initial_score': initial, 'final_score': local_score(points, required),
                    'separations': separations, 'trials': trials, 'ordinal_budget_fallback': fallback}


def portals(data, connections, membership):
    directions = {d['id']: d for d in data.get('directions', DEFAULT_DIRECTIONS)}
    result = []
    for line in connections:
        a, b = line['from'], line['to']
        if membership[a] == membership[b]:
            continue
        weights, vectors = [], []
        for arc in (line['forward'], line.get('reverse')):
            if arc is None:
                continue
            record = arc['record']
            direction = directions.get(arc['direction'], {})
            if arc['key'].startswith('transition:'):
                weight = .25 / len(record['outcomes'])
            elif record.get('kind') in ('random', 'forced', 'data-only'):
                weight = .5 / len(record.get('outcomes') or [record['to']])
            else:
                weight = 4.0 if direction.get('class') == 'planar' else 2.0
            weights.append(weight)
            vector = None
            if direction.get('class') == 'planar' and record.get('layout') != 'listed' and record.get('kind') not in ('random', 'forced', 'data-only'):
                sign = 1 if arc is line['forward'] else -1
                vector = (sign * direction['dx'], sign * direction['dy'])
            vectors.append(vector)
        vector = vectors[0] if all(v == vectors[0] for v in vectors) else None
        result.append((a, b, max(weights), vector))
    return result


def packing_score(points, links, x_step, y_step):
    x0, y0, x1, y1 = extent(points)
    width, height = (x1 - x0 + 1) * x_step, (y1 - y0 + 1) * y_step
    length = wrong_side = 0.0
    for a, b, weight, vector in links:
        if a not in points or b not in points:
            continue
        dx, dy = points[b][0] - points[a][0], points[b][1] - points[a][1]
        length += weight * (abs(dx) * x_step + abs(dy) * y_step)
        if vector is not None and dx * vector[0] + dy * vector[1] <= 0:
            wrong_side += weight
    # Ordinary cross-block direction is a soft preference, not a new hard constraint.
    return wrong_side, length + .25 * (2 * width + 2 * height), width * height, abs(width - 1.6 * height)


def translated(local, shift):
    return {room: (x + shift[0], y + shift[1]) for room, (x, y) in local.items()}


def disjoint(a, b):
    return a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]


def shelf_pack(blocks, room_count):
    positions = {}
    x = y = row_height = 0
    shelf_width = max(6, math.ceil(math.sqrt(room_count)) * 2)
    for local in blocks:
        _, _, right, bottom = extent(local)
        width, height = right + 1, bottom + 1
        if x and x + width > shelf_width:
            x, y, row_height = 0, y + row_height + 1, 0
        positions.update(translated(local, (x, y)))
        x, row_height = x + width + 1, max(row_height, height)
    return positions


def portal_pack(blocks, links, membership, x_step, y_step):
    root = min(range(len(blocks)), key=lambda index: (-len(blocks[index]), index))
    positions = dict(blocks[root])
    placed = {root: extent(positions)}
    pending = set(range(len(blocks))) - {root}
    trace = []
    while pending:
        strengths = Counter()
        for a, b, weight, _ in links:
            i, j = membership[a], membership[b]
            if i in pending and j in placed:
                strengths[i] += weight
            if j in pending and i in placed:
                strengths[j] += weight
        index = min(pending, key=lambda i: (-strengths[i], -len(blocks[i]), i))
        local = blocks[index]
        _, _, right, bottom = extent(local)
        width, height = right + 1, bottom + 1
        outer = extent(positions)
        # Four guaranteed-clear options remain available even if candidate budget fills.
        safe = [(outer[2] + 1, outer[1]), (outer[0] - width, outer[1]),
                (outer[0], outer[3] + 1), (outer[0], outer[1] - height)]
        shifts = set()
        attached = sorted(placed, key=lambda i: (-sum(weight for a, b, weight, _ in links
                           if {membership[a], membership[b]} == {index, i}), i))
        for anchor in attached:
            box = placed[anchor]
            aligns_x = {box[0], box[2] - right, (box[0] + box[2] - right) // 2}
            aligns_y = {box[1], box[3] - bottom, (box[1] + box[3] - bottom) // 2}
            for a, b, _, _ in links:
                if membership[b] == index and membership[a] == anchor:
                    a, b = b, a
                if membership[a] == index and membership[b] == anchor:
                    aligns_x.add(positions[b][0] - local[a][0])
                    aligns_y.add(positions[b][1] - local[a][1])
            candidate = [(x, y) for x in (box[0] - width, box[2] + 1) for y in sorted(aligns_y)]
            candidate += [(x, y) for y in (box[1] - height, box[3] + 1) for x in sorted(aligns_x)]
            for shift in candidate:
                if len(shifts) >= MAX_TRANSLATIONS - 4:
                    break
                shifts.add(shift)
            if len(shifts) >= MAX_TRANSLATIONS - 4:
                break
        shifts.update(safe)
        candidates = []
        for shift in sorted(shifts):
            moved = translated(local, shift)
            box = extent(moved)
            if not all(disjoint(box, other) for other in placed.values()):
                continue
            combined = {**positions, **moved}
            candidates.append((packing_score(combined, links, x_step, y_step) + shift, moved, box, shift))
        _, moved, box, shift = min(candidates, key=lambda item: item[0])
        positions.update(moved)
        placed[index] = box
        pending.remove(index)
        trace.append({'block': index, 'trials': len(shifts), 'valid': len(candidates), 'shift': shift})
    return positions, trace


def compact_place(data, required, connections, width, height, gutter):
    """Return room rectangles and auditable finite-search provenance."""
    graph = nx.Graph()
    graph.add_nodes_from(room['id'] for room in data['rooms'])
    graph.add_edges_from((a, b) for _, a, b, _, _ in required)
    blocks, records, membership = [], [], {}
    used = 0
    for region in sorted(data['regions'], key=lambda r: (r.get('order', 0), r['id'])):
        members = [r['id'] for r in data['rooms'] if r['region'] == region['id']]
        for group in sorted(nx.connected_components(graph.subgraph(members)), key=lambda g: min(g)):
            relevant = [edge for edge in required if edge[1] in group and edge[2] in group]
            local, record = compact_block(sorted(group), relevant, max(0, MAX_SEPARATIONS - used))
            used += len(record['separations'])
            membership.update({room: len(blocks) for room in group})
            records.append({'rooms': sorted(group), 'region': region['id'], **record})
            blocks.append(local)
    links = portals(data, connections, membership)
    x_step, y_step = width + gutter, height + gutter
    shelf = shelf_pack(blocks, len(data['rooms']))
    packed, trace = portal_pack(blocks, links, membership, x_step, y_step)
    options = {'compact-shelf': shelf, 'portal-packed': packed}
    scores = {name: packing_score(points, links, x_step, y_step) for name, points in options.items()}
    chosen = min(options, key=lambda name: (scores[name], name))
    points = options[chosen]
    x0, y0, _, _ = extent(points)
    rooms = {room: {'x': (x - x0) * x_step, 'y': (y - y0) * y_step, 'w': width, 'h': height} for room, (x, y) in points.items()}
    return rooms, {'strategy': 'compact-v1', 'max_separations': MAX_SEPARATIONS, 'separations': used,
                   'max_translations_per_block': MAX_TRANSLATIONS, 'blocks': records,
                   'packing_trials': trace, 'packing_scores': scores, 'chosen_packing': chosen,
                   'coordinate_axes_reused': True, 'source_semantics_changed': False}
