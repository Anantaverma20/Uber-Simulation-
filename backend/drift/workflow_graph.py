"""
Workflow graph for ride-dispatch: request -> match -> fare -> confirm -> payment.
Used to validate legal transitions and derive legal actions per state.
"""

import networkx as nx

# Node names
N_REQUEST = "request"
N_MATCHED = "matched"
N_FARE_DONE = "fare_done"
N_CONFIRMED = "confirmed"
N_PAID = "paid"
N_FAILED = "failed"

PHASE_TO_NODE = {
    0: N_REQUEST,
    1: N_MATCHED,
    2: N_FARE_DONE,
    3: N_CONFIRMED,
    4: N_PAID,
    5: N_FAILED,
}
NODE_TO_PHASE = {v: k for k, v in PHASE_TO_NODE.items()}


def build_workflow_graph() -> nx.DiGraph:
    G = nx.DiGraph()
    G.add_edge(N_REQUEST, N_MATCHED)
    G.add_edge(N_MATCHED, N_FARE_DONE)
    G.add_edge(N_FARE_DONE, N_CONFIRMED)
    G.add_edge(N_CONFIRMED, N_PAID)
    G.add_edge(N_REQUEST, N_FAILED)
    G.add_edge(N_MATCHED, N_FAILED)
    G.add_edge(N_FARE_DONE, N_FAILED)
    G.add_edge(N_CONFIRMED, N_FAILED)
    return G


WORKFLOW_GRAPH = build_workflow_graph()


def is_valid_transition(from_phase: int, to_phase: int) -> bool:
    from_node = PHASE_TO_NODE.get(from_phase)
    to_node = PHASE_TO_NODE.get(to_phase)
    if from_node is None or to_node is None:
        return False
    return WORKFLOW_GRAPH.has_edge(from_node, to_node)


def get_legal_next_phases(phase: int) -> list[int]:
    """Return list of phase indices that are legal next steps from phase."""
    node = PHASE_TO_NODE.get(phase)
    if node is None:
        return []
    return [NODE_TO_PHASE[succ] for succ in WORKFLOW_GRAPH.successors(node)]


def is_terminal(phase: int) -> bool:
    return phase == NODE_TO_PHASE[N_PAID] or phase == NODE_TO_PHASE[N_FAILED]
