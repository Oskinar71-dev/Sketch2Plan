"""Unit tests for domain value objects."""

from __future__ import annotations

import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain.value_objects.confidence import ConfidenceScore
from app.domain.value_objects.coordinates import BoundingBox, Point2D, Segment2D
from app.domain.value_objects.scale import ScaleReference


# ── Point2D ───────────────────────────────────────────────────────────────────

class TestPoint2D:
    def test_distance_to_same_point_is_zero(self) -> None:
        p = Point2D(x=0.0, y=0.0)
        assert p.distance_to(p) == 0.0

    def test_distance_to_known_value(self) -> None:
        a = Point2D(x=0.0, y=0.0)
        b = Point2D(x=3.0, y=4.0)
        assert a.distance_to(b) == pytest.approx(5.0)

    def test_midpoint(self) -> None:
        a = Point2D(x=0.0, y=0.0)
        b = Point2D(x=4.0, y=4.0)
        mid = a.midpoint(b)
        assert mid.x == pytest.approx(2.0)
        assert mid.y == pytest.approx(2.0)

    def test_addition(self) -> None:
        a = Point2D(x=1.0, y=2.0)
        b = Point2D(x=3.0, y=4.0)
        result = a + b
        assert result.x == pytest.approx(4.0)
        assert result.y == pytest.approx(6.0)

    def test_subtraction(self) -> None:
        a = Point2D(x=5.0, y=5.0)
        b = Point2D(x=2.0, y=3.0)
        result = a - b
        assert result.x == pytest.approx(3.0)
        assert result.y == pytest.approx(2.0)

    def test_scalar_multiply(self) -> None:
        p = Point2D(x=2.0, y=3.0)
        result = p * 2.0
        assert result.x == pytest.approx(4.0)
        assert result.y == pytest.approx(6.0)

    def test_immutability(self) -> None:
        p = Point2D(x=1.0, y=1.0)
        with pytest.raises(Exception):
            p.x = 2.0  # type: ignore[misc]

    @given(
        x=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False),
        y=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False),
    )
    @settings(max_examples=200)
    def test_distance_is_non_negative(self, x: float, y: float) -> None:
        origin = Point2D(x=0.0, y=0.0)
        p = Point2D(x=x, y=y)
        assert origin.distance_to(p) >= 0.0

    @given(
        ax=st.floats(min_value=-1e4, max_value=1e4, allow_nan=False),
        ay=st.floats(min_value=-1e4, max_value=1e4, allow_nan=False),
        bx=st.floats(min_value=-1e4, max_value=1e4, allow_nan=False),
        by=st.floats(min_value=-1e4, max_value=1e4, allow_nan=False),
    )
    @settings(max_examples=200)
    def test_distance_symmetric(self, ax: float, ay: float, bx: float, by: float) -> None:
        a = Point2D(x=ax, y=ay)
        b = Point2D(x=bx, y=by)
        assert a.distance_to(b) == pytest.approx(b.distance_to(a))


# ── Segment2D ─────────────────────────────────────────────────────────────────

class TestSegment2D:
    def test_length_horizontal(self) -> None:
        s = Segment2D(
            start=Point2D(x=0.0, y=0.0),
            end=Point2D(x=1000.0, y=0.0),
        )
        assert s.length_mm == pytest.approx(1000.0)

    def test_midpoint(self) -> None:
        s = Segment2D(
            start=Point2D(x=0.0, y=0.0),
            end=Point2D(x=200.0, y=200.0),
        )
        mid = s.midpoint
        assert mid.x == pytest.approx(100.0)
        assert mid.y == pytest.approx(100.0)

    def test_angle_horizontal_is_zero(self) -> None:
        s = Segment2D(
            start=Point2D(x=0.0, y=0.0),
            end=Point2D(x=100.0, y=0.0),
        )
        assert s.angle_deg == pytest.approx(0.0)

    def test_angle_vertical_is_90(self) -> None:
        s = Segment2D(
            start=Point2D(x=0.0, y=0.0),
            end=Point2D(x=0.0, y=100.0),
        )
        assert s.angle_deg == pytest.approx(90.0)

    def test_from_pixel_coords(self) -> None:
        seg = Segment2D.from_pixel_coords(0, 0, 200, 0, pixels_per_mm=10.0, seg_id="s1")
        assert seg.length_mm == pytest.approx(20.0)
        assert seg.id == "s1"

    def test_direction_unit_vector(self) -> None:
        s = Segment2D(
            start=Point2D(x=0.0, y=0.0),
            end=Point2D(x=100.0, y=0.0),
        )
        dx, dy = s.direction_vector()
        assert dx == pytest.approx(1.0)
        assert dy == pytest.approx(0.0)

    def test_zero_length_direction_vector(self) -> None:
        s = Segment2D(
            start=Point2D(x=5.0, y=5.0),
            end=Point2D(x=5.0, y=5.0),
        )
        dx, dy = s.direction_vector()
        assert dx == 0.0
        assert dy == 0.0


# ── BoundingBox ───────────────────────────────────────────────────────────────

class TestBoundingBox:
    def test_from_points(self) -> None:
        points = [
            Point2D(x=0.0, y=0.0),
            Point2D(x=300.0, y=500.0),
            Point2D(x=150.0, y=250.0),
        ]
        bbox = BoundingBox.from_points(points)
        assert bbox.min_x == 0.0
        assert bbox.min_y == 0.0
        assert bbox.max_x == 300.0
        assert bbox.max_y == 500.0

    def test_dimensions(self) -> None:
        bbox = BoundingBox(min_x=0.0, min_y=0.0, max_x=4000.0, max_y=3000.0)
        assert bbox.width_mm == pytest.approx(4000.0)
        assert bbox.height_mm == pytest.approx(3000.0)
        assert bbox.area_mm2 == pytest.approx(12_000_000.0)

    def test_empty_points_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            BoundingBox.from_points([])


# ── ScaleReference ────────────────────────────────────────────────────────────

class TestScaleReference:
    def test_pixels_per_mm(self) -> None:
        # 200px segment = 4000mm → 0.05 px/mm
        ref = ScaleReference(
            pixel_start=Point2D(x=100.0, y=0.0),
            pixel_end=Point2D(x=300.0, y=0.0),
            real_length_mm=4000.0,
        )
        assert ref.pixels_per_mm == pytest.approx(200.0 / 4000.0)

    def test_mm_per_pixel(self) -> None:
        ref = ScaleReference(
            pixel_start=Point2D(x=0.0, y=0.0),
            pixel_end=Point2D(x=200.0, y=0.0),
            real_length_mm=4000.0,
        )
        assert ref.mm_per_pixel == pytest.approx(4000.0 / 200.0)

    def test_round_trip_conversion(self) -> None:
        ref = ScaleReference(
            pixel_start=Point2D(x=0.0, y=0.0),
            pixel_end=Point2D(x=720.0, y=0.0),
            real_length_mm=4250.0,
        )
        mm = ref.pixels_to_mm(720.0)
        px = ref.mm_to_pixels(mm)
        assert px == pytest.approx(720.0, rel=1e-9)

    def test_non_positive_length_raises(self) -> None:
        with pytest.raises(ValueError):
            ScaleReference(
                pixel_start=Point2D(x=0.0, y=0.0),
                pixel_end=Point2D(x=100.0, y=0.0),
                real_length_mm=0.0,
            )
