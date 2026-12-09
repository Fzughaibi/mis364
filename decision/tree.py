"""The decision tree in Graphviz DOT, with the path of a decision highlighted.

Same logic as the decision table: C1 first (the most important condition), then C2, then C4
on the ordering branches or C3 on the non-ordering branch. Leaves are the table's rules.
"""

from __future__ import annotations

from dataclasses import dataclass

from decision.model import ACTION_BY_CODE, RULES, Decision

NODE_TEXT: dict[str, str] = {
    "C1": "C1: المخزون منخفض؟",
    "C2": "C2: سينفد قبل وصول الطلب؟",
    "C3": "C3: المنتج راكد؟",
    "C4": "C4: القيمة > حد الموافقة؟",
}

COLOURS = {"ink": "#111214", "brass": "#B08A4E", "line": "#B9AE98", "bone": "#F5F1E9",
           "ember": "#A8462A", "dim": "#8A8680"}


@dataclass(frozen=True)
class Edge:
    parent: str
    child: str
    answer: str  # "Y" or "N"


# node id -> condition code (decision nodes) ; leaves are "R1".."R8"
DECISION_NODES: dict[str, str] = {
    "n1": "C1", "n2": "C2", "n3": "C2", "n4": "C4", "n5": "C4", "n6": "C4", "n8": "C3",
}
EDGES: tuple[Edge, ...] = (
    Edge("n1", "n2", "Y"), Edge("n1", "n3", "N"),
    Edge("n2", "n4", "Y"), Edge("n2", "n5", "N"),
    Edge("n3", "n6", "Y"), Edge("n3", "n8", "N"),
    Edge("n4", "R2", "Y"), Edge("n4", "R1", "N"),
    Edge("n5", "R4", "Y"), Edge("n5", "R3", "N"),
    Edge("n6", "R6", "Y"), Edge("n6", "R5", "N"),
    Edge("n8", "R7", "Y"), Edge("n8", "R8", "N"),
)


def path_for(values: dict[str, bool]) -> list[str]:
    """Node ids from the root to the leaf that these condition values reach."""
    node, path = "n1", ["n1"]
    while node in DECISION_NODES:
        answer = "Y" if values[DECISION_NODES[node]] else "N"
        node = next(e.child for e in EDGES if e.parent == node and e.answer == answer)
        path.append(node)
    return path


def leaf_label(rule_no: int) -> str:
    rule = next(r for r in RULES if r.number == rule_no)
    actions = "\\n".join(ACTION_BY_CODE[a].label for a in rule.actions)
    return f"القاعدة {rule_no}\\n{actions}"


def _node_line(node: str, on_path: bool) -> str:
    colour = COLOURS["brass"] if on_path else COLOURS["line"]
    width = "3" if on_path else "1.2"
    if node in DECISION_NODES:
        return (f'{node} [label="{NODE_TEXT[DECISION_NODES[node]]}", shape=box, style="rounded,filled", '
                f'fillcolor="{COLOURS["bone"]}", color="{colour}", penwidth={width}];')
    fill = "#F1E3C9" if on_path else "white"
    return (f'{node} [label="{leaf_label(int(node[1:]))}", shape=box, style="filled", '
            f'fillcolor="{fill}", color="{colour}", penwidth={width}];')


def _edge_line(edge: Edge, on_path: bool) -> str:
    label = "نعم" if edge.answer == "Y" else "لا"
    colour = COLOURS["brass"] if on_path else COLOURS["dim"]
    width = "3" if on_path else "1"
    return f'{edge.parent} -> {edge.child} [label=" {label} ", color="{colour}", penwidth={width}];'


def to_dot(decision: Decision | None = None, font: str = "IBM Plex Sans Arabic, Tahoma") -> str:
    """The whole tree as DOT; the decision's path (if any) is drawn thick in brass."""
    path = path_for(decision.values) if decision else []
    pairs = set(zip(path, path[1:]))
    nodes = list(DECISION_NODES) + [f"R{r.number}" for r in RULES]
    lines = ["digraph G {", "rankdir=RL;", f'node [fontname="{font}", fontsize=12];',
             f'edge [fontname="{font}", fontsize=11];']
    lines += [_node_line(n, n in path) for n in nodes]
    lines += [_edge_line(e, (e.parent, e.child) in pairs) for e in EDGES]
    return "\n".join(lines + ["}"])
