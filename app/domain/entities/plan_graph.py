"""PlanGraph — central domain aggregate.

The PlanGraph is the authoritative representation of a reconstructed floor plan.
It wraps a NetworkX graph internally but exposes only domain-level operations.

Key invariant:
    - The NetworkX graph is PRIVATE. No other module may access it directly.
    - All geometric decisions (coordinates, closures, constraints) are resolved
      here, not in the AI adapter.
"""

from __future__ import annotations

from uuid import uuid4

import networkx as nx

from app.domain.entities.dimension import Dimension
from app.domain.entities.opening import Opening
from app.domain.entities.room import Room
from app.domain.entities.wall import Wall
from app.domain.entities.validation_report import ValidationReport
from app.domain.value_objects.coordinates import Point2D


# ── node / edge data keys ─────────────────────────────────────────────────────
_NODE_POINT = "point"   # Point2D stored on each node
_EDGE_WALL = "wall"     # Wall stored on each edge


class PlanGraph:
    """Topological + geometric representation of a floor plan.

    Nodes are wall endpoints (Point2D in mm).
    Edges are walls connecting two endpoint nodes.

    Rooms, openings, and dimensions are stored as separate registries
    (dicts keyed by their entity IDs) because they are not graph topology.
    """

    def __init__(self, graph_id: str | None = None) -> None:
        """Initialise an empty PlanGraph."""
        self.id: str = graph_id or str(uuid4())
        self._graph: nx.Graph = nx.Graph()
        self._openings: dict[str, Opening] = {}
        self._rooms: dict[str, Room] = {}
        self._dimensions: dict[str, Dimension] = {}
        self._validation_report: ValidationReport | None = None

    # ── node helpers ──────────────────────────────────────────────────────────

    def _node_key(self, point: Point2D) -> str:
        """Derive a stable string key from a point (rounded to 0.01 mm)."""
        return f"{point.x:.2f},{point.y:.2f}"

    def add_node(self, point: Point2D) -> str:
        """Add a node at *point* if it does not already exist.

        Returns:
            The node key used in the underlying graph.
        """
        key = self._node_key(point)
        if key not in self._graph:
            self._graph.add_node(key, **{_NODE_POINT: point})
        return key

    def get_node_point(self, node_key: str) -> Point2D:
        """Retrieve the Point2D for a node key."""
        return self._graph.nodes[node_key][_NODE_POINT]  # type: ignore[no-any-return]

    def node_keys(self) -> list[str]:
        """All node keys in the graph."""
        return list(self._graph.nodes)

    # ── wall helpers ──────────────────────────────────────────────────────────

    def add_wall(self, wall: Wall) -> None:
        """Add a wall as a graph edge between its two axis endpoints.

        If the endpoint nodes do not yet exist they are created automatically.
        """
        u = self.add_node(wall.axis.start)
        v = self.add_node(wall.axis.end)
        self._graph.add_edge(u, v, **{_EDGE_WALL: wall})

    def get_wall(self, u: str, v: str) -> Wall | None:
        """Retrieve the Wall on the edge (u, v), or None if absent."""
        if not self._graph.has_edge(u, v):
            return None
        return self._graph[u][v].get(_EDGE_WALL)  # type: ignore[no-any-return]

    def walls(self) -> list[Wall]:
        """All walls in the graph."""
        return [
            data[_EDGE_WALL]
            for _, _, data in self._graph.edges(data=True)
            if _EDGE_WALL in data
        ]

    def wall_count(self) -> int:
        """Number of walls."""
        return len(self._graph.edges)

    def node_count(self) -> int:
        """Number of nodes (wall endpoints)."""
        return len(self._graph.nodes)

    # ── opening / room / dimension registries ─────────────────────────────────

    def add_opening(self, opening: Opening) -> None:
        """Register an opening."""
        self._openings[opening.id] = opening

    def get_opening(self, opening_id: str) -> Opening | None:
        """Retrieve an opening by ID."""
        return self._openings.get(opening_id)

    def openings(self) -> list[Opening]:
        """All openings."""
        return list(self._openings.values())

    def add_room(self, room: Room) -> None:
        """Register a room."""
        self._rooms[room.id] = room

    def get_room(self, room_id: str) -> Room | None:
        """Retrieve a room by ID."""
        return self._rooms.get(room_id)

    def rooms(self) -> list[Room]:
        """All rooms."""
        return list(self._rooms.values())

    def add_dimension(self, dimension: Dimension) -> None:
        """Register a dimension annotation."""
        self._dimensions[dimension.id] = dimension

    def dimensions(self) -> list[Dimension]:
        """All dimension annotations."""
        return list(self._dimensions.values())

    # ── validation report ─────────────────────────────────────────────────────

    def set_validation_report(self, report: ValidationReport) -> None:
        """Attach the latest validation report to this graph."""
        self._validation_report = report

    def get_validation_report(self) -> ValidationReport | None:
        """Return the most recent validation report, or None."""
        return self._validation_report

    # ── topology queries ──────────────────────────────────────────────────────

    def is_connected(self) -> bool:
        """True if the graph is fully connected (no isolated wall segments)."""
        if self._graph.number_of_nodes() == 0:
            return True
        return nx.is_connected(self._graph)

    def find_cycles(self) -> list[list[str]]:
        """Return all minimal cycles (node-key lists) in the graph.

        Each cycle represents a candidate enclosed room.
        """
        return nx.cycle_basis(self._graph)

    def nodes_for_wall(self, wall_id: str) -> tuple[str, str] | None:
        """Return the (u, v) node key pair for the edge carrying *wall_id*."""
        for u, v, data in self._graph.edges(data=True):
            wall: Wall | None = data.get(_EDGE_WALL)
            if wall is not None and wall.id == wall_id:
                return (u, v)
        return None

    def neighbours(self, node_key: str) -> list[str]:
        """Node keys adjacent to *node_key*."""
        return list(self._graph.neighbors(node_key))

    # ── serialisation helpers ─────────────────────────────────────────────────

    def to_dict(self) -> dict[str, object]:
        """Serialise the PlanGraph to a plain dict (for persistence)."""
        return {
            "id": self.id,
            "walls": [w.model_dump() for w in self.walls()],
            "openings": [o.model_dump() for o in self.openings()],
            "rooms": [r.model_dump() for r in self.rooms()],
            "dimensions": [d.model_dump() for d in self.dimensions()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> PlanGraph:
        """Reconstruct a PlanGraph from a serialised dict."""
        from app.domain.entities.dimension import Dimension
        from app.domain.entities.opening import Opening
        from app.domain.entities.room import Room
        from app.domain.entities.wall import Wall

        graph = cls(graph_id=str(data["id"]))
        for wall_data in data.get("walls", []):  # type: ignore[union-attr]
            graph.add_wall(Wall.model_validate(wall_data))
        for opening_data in data.get("openings", []):  # type: ignore[union-attr]
            graph.add_opening(Opening.model_validate(opening_data))
        for room_data in data.get("rooms", []):  # type: ignore[union-attr]
            graph.add_room(Room.model_validate(room_data))
        for dim_data in data.get("dimensions", []):  # type: ignore[union-attr]
            graph.add_dimension(Dimension.model_validate(dim_data))
        return graph
