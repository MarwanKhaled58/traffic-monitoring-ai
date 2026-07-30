"""
Result service layer.

This module stores counted vehicle events and builds session result responses.
"""

import uuid
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.count_summary import CountSummary
from app.models.session import MonitoringSession
from app.models.vehicle_event import VehicleEvent
from app.models.video_segment import VideoSegment
from app.models.processing_job import ProcessingJob
from app.models.vehicle_track import VehicleTrack


class ResultsValidationError(Exception):
    """
    Raised when results cannot be retrieved or stored.
    """


def _event_is_inside_accepted_boundary(
    video_segment: VideoSegment,
    local_timestamp_seconds: float,
    boundary_overlap_seconds: int,
    boundary_policy: str,
) -> bool:
    """
    Decide whether an event should be accepted for aggregation.

    For overlap-based segmentation:
    - Segment 1 is counted normally.
    - Later segments ignore the first overlap seconds to reduce double-counting.
    """

    if boundary_policy != "overlap_and_ignore_boundary":
        return True

    if video_segment.segment_index <= 1:
        return True

    return local_timestamp_seconds >= boundary_overlap_seconds


def store_segment_ai_results(
    db: Session,
    processing_job: ProcessingJob,
    video_segment: VideoSegment,
    ai_result: dict[str, Any],
) -> None:
    """
    Store counted events for one processed segment and rebuild session summaries.

    This function deletes old events for the same segment first.
    This makes re-processing safer during development.
    """

    monitoring_session = db.get(MonitoringSession, processing_job.session_id)

    if monitoring_session is None:
        raise ResultsValidationError("Session not found while storing results.")

    db.execute(
        delete(VehicleEvent).where(
            VehicleEvent.video_segment_id == video_segment.id,
        )
    )

    for event in ai_result.get("events", []):
        local_timestamp = float(event["local_timestamp_seconds"])

        if not _event_is_inside_accepted_boundary(
            video_segment=video_segment,
            local_timestamp_seconds=local_timestamp,
            boundary_overlap_seconds=monitoring_session.boundary_overlap_seconds,
            boundary_policy=monitoring_session.boundary_policy,
        ):
            continue

        global_timestamp = (
            video_segment.segment_start_time_seconds + local_timestamp
        )

        vehicle_event = VehicleEvent(
            session_id=processing_job.session_id,
            video_segment_id=video_segment.id,
            processing_job_id=processing_job.id,
            vehicle_class=event["vehicle_class"],
            track_id=event.get("track_id"),
            frame_index=event.get("frame_index"),
            local_timestamp_seconds=local_timestamp,
            global_timestamp_seconds=global_timestamp,
            direction=event["direction"],
        )

        db.add(vehicle_event)

    _rebuild_count_summaries(
        db=db,
        session_id=processing_job.session_id,
    )

    db.flush()


def _rebuild_count_summaries(
    db: Session,
    session_id: uuid.UUID,
) -> None:
    """
    Rebuild count summaries from stored vehicle events.
    """

    db.execute(
        delete(CountSummary).where(
            CountSummary.session_id == session_id,
        )
    )

    rows = db.execute(
        select(
            VehicleEvent.vehicle_class,
            func.count(VehicleEvent.id),
        )
        .where(VehicleEvent.session_id == session_id)
        .group_by(VehicleEvent.vehicle_class)
    ).all()

    for vehicle_class, count in rows:
        db.add(
            CountSummary(
                session_id=session_id,
                vehicle_class=vehicle_class,
                count=int(count),
            )
        )

    db.flush()


def get_session_results(
    db: Session,
    session_id: uuid.UUID,
) -> dict[str, Any]:
    """
    Return aggregated moving-vehicle counts from stored AI tracks.

    Parked vehicles are excluded because the traffic count represents
    vehicles that moved through the monitored scene.
    """

    monitoring_session = db.get(
        MonitoringSession,
        session_id,
    )

    if monitoring_session is None:
        raise ResultsValidationError("Session not found.")

    count_rows = db.execute(
        select(
            VehicleTrack.vehicle_class,
            func.count(VehicleTrack.id),
        )
        .where(
            VehicleTrack.session_id == session_id,
            VehicleTrack.motion_status == "moving",
            VehicleTrack.is_duplicate.is_(False),
        )
        .group_by(VehicleTrack.vehicle_class)
    ).all()

    counts_by_class = {
        str(vehicle_class): int(vehicle_count)
        for vehicle_class, vehicle_count in count_rows
    }

    return {
        "session_id": session_id,
        "total_count": sum(counts_by_class.values()),
        "counts_by_class": counts_by_class,
        "events": [],
    }
