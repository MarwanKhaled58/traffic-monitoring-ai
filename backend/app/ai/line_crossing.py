"""
Line-crossing geometry utilities.

This module contains pure geometry logic used by the AI processor.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    """
    2D point on a video frame.
    """

    x: float
    y: float


def _orientation(a: Point, b: Point, c: Point) -> float:
    """
    Return orientation value for three points.
    """

    return (b.y - a.y) * (c.x - b.x) - (b.x - a.x) * (c.y - b.y)


def _segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    """
    Check whether line segment AB intersects line segment CD.
    """

    o1 = _orientation(a, b, c)
    o2 = _orientation(a, b, d)
    o3 = _orientation(c, d, a)
    o4 = _orientation(c, d, b)

    return (o1 * o2 < 0) and (o3 * o4 < 0)


def movement_matches_direction(
    previous_point: Point,
    current_point: Point,
    direction: str,
) -> bool:
    """
    Check whether object movement matches selected counting direction.
    """

    dx = current_point.x - previous_point.x
    dy = current_point.y - previous_point.y

    if direction == "left_to_right":
        return dx > 0

    if direction == "right_to_left":
        return dx < 0

    if direction == "top_to_bottom":
        return dy > 0

    if direction == "bottom_to_top":
        return dy < 0

    return False


def crossed_counting_line(
    previous_point: Point,
    current_point: Point,
    line_start: Point,
    line_end: Point,
    direction: str,
) -> bool:
    """
    Check whether an object moved across the counting line
    in the selected direction.
    """

    return _segments_intersect(
        previous_point,
        current_point,
        line_start,
        line_end,
    ) and movement_matches_direction(
        previous_point,
        current_point,
        direction,
    )