"""Unit tests for the application layer."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.application.bus.command_bus import Command, CommandBus
from app.application.bus.event_bus import EventBus
from app.application.dto.export_dto import ExportInputDTO
from app.application.use_cases.calibrate_scale import (
    CalibrateScaleCommand,
    CalibrateScaleUseCase,
)
from app.application.use_cases.export_plan import ExportPlanUseCase
from app.application.use_cases.load_image import LoadImageCommand, LoadImageUseCase
from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.validation_report import (
    Severity,
    ValidationFinding,
    ValidationReport,
)
from app.domain.entities.wall import Wall
from app.domain.events.base import DomainEvent
from app.domain.value_objects.coordinates import Point2D, Segment2D


# ── EventBus ──────────────────────────────────────────────────────────────────

class TestEventBus:
    def test_subscribe_and_publish(self) -> None:
        bus = EventBus()
        received: list[DomainEvent] = []
        bus.subscribe(DomainEvent, received.append)
        event = DomainEvent()
        bus.publish(event)
        assert received == [event]

    def test_multiple_subscribers(self) -> None:
        bus = EventBus()
        received_a: list[DomainEvent] = []
        received_b: list[DomainEvent] = []
        bus.subscribe(DomainEvent, received_a.append)
        bus.subscribe(DomainEvent, received_b.append)
        event = DomainEvent()
        bus.publish(event)
        assert received_a == [event]
        assert received_b == [event]

    def test_handler_exception_does_not_stop_other_handlers(self) -> None:
        bus = EventBus()
        received: list[DomainEvent] = []

        def bad_handler(e: DomainEvent) -> None:
            raise RuntimeError("boom")

        bus.subscribe(DomainEvent, bad_handler)
        bus.subscribe(DomainEvent, received.append)
        bus.publish(DomainEvent())
        assert len(received) == 1

    def test_unsubscribe_stops_delivery(self) -> None:
        bus = EventBus()
        received: list[DomainEvent] = []
        bus.subscribe(DomainEvent, received.append)
        bus.unsubscribe(DomainEvent, received.append)
        bus.publish(DomainEvent())
        assert received == []

    def test_publish_only_to_matching_type(self) -> None:
        from app.domain.events.plan_events import ImageLoaded

        bus = EventBus()
        generic: list[DomainEvent] = []
        specific: list[DomainEvent] = []
        bus.subscribe(DomainEvent, generic.append)
        bus.subscribe(ImageLoaded, specific.append)

        bus.publish(ImageLoaded(project_id="p1", image_path=Path("x.png")))
        bus.publish(DomainEvent())

        assert len(specific) == 1
        assert len(generic) == 1  # DomainEvent only receives DomainEvent, not subclasses


# ── CommandBus ────────────────────────────────────────────────────────────────

class TestCommandBus:
    def test_dispatch_calls_handler(self) -> None:
        bus = CommandBus()
        handled: list[Command] = []
        bus.register(Command, handled.append)
        cmd = Command()
        bus.dispatch(cmd)
        assert handled == [cmd]

    def test_double_register_raises(self) -> None:
        bus = CommandBus()
        bus.register(Command, lambda c: None)
        with pytest.raises(ValueError, match="already registered"):
            bus.register(Command, lambda c: None)

    def test_dispatch_unregistered_raises(self) -> None:
        bus = CommandBus()
        with pytest.raises(KeyError, match="No handler"):
            bus.dispatch(Command())


# ── CalibrateScaleUseCase ─────────────────────────────────────────────────────

class TestCalibrateScaleUseCase:
    def test_returns_valid_scale(self) -> None:
        uc = CalibrateScaleUseCase()
        cmd = CalibrateScaleCommand(
            project_id="p1",
            pixel_start=(0.0, 0.0),
            pixel_end=(200.0, 0.0),
            real_length_mm=4000.0,
        )
        scale = uc.execute(cmd)
        assert scale.pixels_per_mm == pytest.approx(200.0 / 4000.0)

    def test_publishes_event(self) -> None:
        from app.domain.events.plan_events import ScaleCalibrated

        bus = EventBus()
        events: list[DomainEvent] = []
        bus.subscribe(ScaleCalibrated, events.append)

        uc = CalibrateScaleUseCase(event_bus=bus)
        uc.execute(CalibrateScaleCommand(
            project_id="p1",
            pixel_start=(0.0, 0.0),
            pixel_end=(100.0, 0.0),
            real_length_mm=2000.0,
        ))
        assert len(events) == 1

    def test_coincident_points_raises(self) -> None:
        uc = CalibrateScaleUseCase()
        with pytest.raises(ValueError):
            uc.execute(CalibrateScaleCommand(
                project_id="p1",
                pixel_start=(100.0, 100.0),
                pixel_end=(100.0, 100.0),
                real_length_mm=1000.0,
            ))


# ── LoadImageUseCase ──────────────────────────────────────────────────────────

class TestLoadImageUseCase:
    def test_nonexistent_file_raises(self) -> None:
        uc = LoadImageUseCase()
        with pytest.raises(FileNotFoundError):
            uc.execute(LoadImageCommand(
                project_id="p1",
                image_path=Path("/nonexistent/path.png"),
            ))

    def test_unsupported_extension_raises(self, tmp_path: Path) -> None:
        bad_file = tmp_path / "sketch.docx"
        bad_file.write_bytes(b"not an image")
        uc = LoadImageUseCase()
        with pytest.raises(ValueError, match="Unsupported"):
            uc.execute(LoadImageCommand(project_id="p1", image_path=bad_file))

    def test_valid_image_returns_source_image(self, tmp_image_path: Path) -> None:
        uc = LoadImageUseCase()
        source_image = uc.execute(LoadImageCommand(
            project_id="p1",
            image_path=tmp_image_path,
        ))
        assert source_image.original_path == tmp_image_path
        assert source_image.width_px > 0
        assert source_image.height_px > 0


# ── ExportPlanUseCase ─────────────────────────────────────────────────────────

def _valid_graph() -> PlanGraph:
    graph = PlanGraph()
    graph.add_wall(Wall(
        axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=4000, y=0)),
        thickness_mm=120,
    ))
    graph.set_validation_report(ValidationReport(is_closed=True))
    return graph


def _graph_with_errors() -> PlanGraph:
    graph = PlanGraph()
    graph.add_wall(Wall(
        axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=4000, y=0)),
        thickness_mm=120,
    ))
    report = ValidationReport(
        findings=[ValidationFinding(
            severity=Severity.ERROR,
            message="Graph is disconnected.",
            rule_name="graph_connected",
        )],
        is_closed=False,
    )
    graph.set_validation_report(report)
    return graph


class TestExportPlanUseCase:
    def test_export_json_success(self, tmp_path: Path) -> None:
        graph = _valid_graph()
        uc = ExportPlanUseCase(plan_graph_provider=lambda gid: graph)
        dto = ExportInputDTO(
            project_id="p1",
            plan_graph_id=graph.id,
            format="json",
            output_path=tmp_path / "plan.json",
        )
        result = uc.execute(dto)
        assert result.success is True
        assert result.output_path.exists()

    def test_export_refused_when_errors(self, tmp_path: Path) -> None:
        graph = _graph_with_errors()
        uc = ExportPlanUseCase(plan_graph_provider=lambda gid: graph)
        dto = ExportInputDTO(
            project_id="p1",
            plan_graph_id=graph.id,
            format="json",
            output_path=tmp_path / "plan.json",
        )
        result = uc.execute(dto)
        assert result.success is False
        assert "blocking errors" in result.error_message

    def test_export_fails_for_missing_graph(self, tmp_path: Path) -> None:
        uc = ExportPlanUseCase(plan_graph_provider=lambda gid: None)
        dto = ExportInputDTO(
            project_id="p1",
            plan_graph_id="missing-id",
            format="json",
            output_path=tmp_path / "plan.json",
        )
        result = uc.execute(dto)
        assert result.success is False
        assert "not found" in result.error_message

    def test_publishes_exported_event(self, tmp_path: Path) -> None:
        from app.domain.events.plan_events import PlanExported

        bus = EventBus()
        events: list[DomainEvent] = []
        bus.subscribe(PlanExported, events.append)

        graph = _valid_graph()
        uc = ExportPlanUseCase(
            plan_graph_provider=lambda gid: graph,
            event_bus=bus,
        )
        uc.execute(ExportInputDTO(
            project_id="p1",
            plan_graph_id=graph.id,
            format="json",
            output_path=tmp_path / "plan.json",
        ))
        assert len(events) == 1
