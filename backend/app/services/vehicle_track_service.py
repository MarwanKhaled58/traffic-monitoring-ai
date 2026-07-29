"""
Vehicle track storage service.

This module stores vehicle-presence analyzer results in the vehicle_tracks
table.

Responsibilities:
- validate analyzer output;
- replace old tracks when a segment is reprocessed;
- insert moving and parked track summaries;
- mark duplicate relationships when provided;
- keep database writes isolated from AI code.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.processing_job import ProcessingJob
from app.models.session import MonitoringSession
from app.models.vehicle_track import VehicleTrack
from app.models.video_segment import VideoSegment


class VehicleTrackValidationError(Exception):
    """
    Raised when vehicle-track data cannot be stored safely.
    """


_REQUIRED_TRACK_FIELDS = {
    "source_track_id",
    "vehicle_class",
    "motion_status",
    "first_frame",
    "last_frame",
    "tracked_frames_count",
    "first_timestamp_seconds",
    "last_timestamp_seconds",
    "first_center_x",
    "first_center_y",
    "last_center_x",
    "last_center_y",
    "total_distance_pixels",
    "displacement_pixels",
    "bbox_x1",
    "bbox_y1",
    "bbox_x2",
    "bbox_y2",
}


def _validate_track_payload(
    track: dict[str, Any],
) -> None:
    missing_fields = sorted(
        field_name
        for field_name in _REQUIRED_TRACK_FIELDS
        if field_name not in track
    )

    if missing_fields:
        raise VehicleTrackValidationError(
            "Track payload is missing required fields: "
            + ", ".join(missing_fields)
        )

    motion_status = str(track["motion_status"])

    if motion_status not in {"moving", "parked"}:
        raise VehicleTrackValidationError(
            f"Invalid motion_status: {motion_status}"
        )

    if int(track["tracked_frames_count"]) <= 0:
        raise VehicleTrackValidationError(
            "tracked_frames_count must be greater than zero."
        )

    if int(track["last_frame"]) < int(track["first_frame"]):
        raise VehicleTrackValidationError(
            "last_frame cannot be smaller than first_frame."
        )

    if (
        float(track["last_timestamp_seconds"])
        < float(track["first_timestamp_seconds"])
    ):
        raise VehicleTrackValidationError(
            "last_timestamp_seconds cannot be smaller than "
            "first_timestamp_seconds."
        )

    bbox_x1 = float(track["bbox_x1"])
    bbox_y1 = float(track["bbox_y1"])
    bbox_x2 = float(track["bbox_x2"])
    bbox_y2 = float(track["bbox_y2"])

    if bbox_x2 <= bbox_x1 or bbox_y2 <= bbox_y1:
        raise VehicleTrackValidationError(
            "Track bounding box dimensions are invalid."
        )


def _get_session_or_raise(
    db: Session,
    session_id: uuid.UUID,
) -> MonitoringSession:
    monitoring_session = db.get(
        MonitoringSession,
        session_id,
    )

    if monitoring_session is None:
        raise VehicleTrackValidationError(
            "Monitoring session not found."
        )

    return monitoring_session


def _get_segment_or_raise(
    db: Session,
    video_segment: VideoSegment,
) -> VideoSegment:
    stored_segment = db.get(
        VideoSegment,
        video_segment.id,
    )

    if stored_segment is None:
        raise VehicleTrackValidationError(
            "Video segment not found."
        )

    return stored_segment


def _get_processing_job_or_raise(
    db: Session,
    processing_job: ProcessingJob,
) -> ProcessingJob:
    stored_job = db.get(
        ProcessingJob,
        processing_job.id,
    )

    if stored_job is None:
        raise VehicleTrackValidationError(
            "Processing job not found."
        )

    return stored_job


def delete_tracks_for_segment(
    db: Session,
    video_segment_id: uuid.UUID,
) -> int:
    """
    Delete existing tracks for a segment.

    This allows safe reprocessing during development.
    """

    track_ids = db.execute(
        select(VehicleTrack.id).where(
            VehicleTrack.video_segment_id
            == video_segment_id,
        )
    ).scalars().all()

    if not track_ids:
        return 0

    db.execute(
        delete(VehicleTrack).where(
            VehicleTrack.video_segment_id
            == video_segment_id,
        )
    )

    db.flush()

    return len(track_ids)


def store_vehicle_tracks(
    db: Session,
    processing_job: ProcessingJob,
    video_segment: VideoSegment,
    ai_result: dict[str, Any],
) -> list[VehicleTrack]:
    """
    Store all valid analyzer tracks for one video segment.

    Existing tracks for the same segment are deleted first so reprocessing
    does not create duplicates.

    Returns:
        list[VehicleTrack]: Newly inserted ORM objects.
    """

    _get_session_or_raise(
        db=db,
        session_id=processing_job.session_id,
    )

    stored_job = _get_processing_job_or_raise(
        db=db,
        processing_job=processing_job,
    )

    stored_segment = _get_segment_or_raise(
        db=db,
        video_segment=video_segment,
    )

    if stored_segment.session_id != stored_job.session_id:
        raise VehicleTrackValidationError(
            "Processing job and video segment belong to different sessions."
        )

    tracks_payload = ai_result.get("tracks")

    if tracks_payload is None:
        raise VehicleTrackValidationError(
            "Analyzer result does not contain a tracks collection."
        )

    if not isinstance(tracks_payload, list):
        raise VehicleTrackValidationError(
            "Analyzer result tracks must be a list."
        )

    delete_tracks_for_segment(
        db=db,
        video_segment_id=stored_segment.id,
    )

    stored_tracks: list[VehicleTrack] = []

    for track_payload in tracks_payload:
        if not isinstance(track_payload, dict):
            raise VehicleTrackValidationError(
                "Every track payload must be an object."
            )

        _validate_track_payload(track_payload)

        vehicle_track = VehicleTrack(
            session_id=stored_job.session_id,
            video_segment_id=stored_segment.id,
            processing_job_id=stored_job.id,
            segment_index=stored_segment.segment_index,
            source_track_id=int(
                track_payload["source_track_id"]
            ),
            vehicle_class=str(
                track_payload["vehicle_class"]
            ),
            motion_status=str(
                track_payload["motion_status"]
            ),
            first_frame=int(
                track_payload["first_frame"]
            ),
            last_frame=int(
                track_payload["last_frame"]
            ),
            tracked_frames_count=int(
                track_payload["tracked_frames_count"]
            ),
            first_timestamp_seconds=float(
                track_payload["first_timestamp_seconds"]
            ),
            last_timestamp_seconds=float(
                track_payload["last_timestamp_seconds"]
            ),
            first_center_x=float(
                track_payload["first_center_x"]
            ),
            first_center_y=float(
                track_payload["first_center_y"]
            ),
            last_center_x=float(
                track_payload["last_center_x"]
            ),
            last_center_y=float(
                track_payload["last_center_y"]
            ),
            total_distance_pixels=float(
                track_payload["total_distance_pixels"]
            ),
            displacement_pixels=float(
                track_payload["displacement_pixels"]
            ),
            bbox_x1=float(
                track_payload["bbox_x1"]
            ),
            bbox_y1=float(
                track_payload["bbox_y1"]
            ),
            bbox_x2=float(
                track_payload["bbox_x2"]
            ),
            bbox_y2=float(
                track_payload["bbox_y2"]
            ),
            is_duplicate=False,
            duplicate_of_track_id=None,
        )

        db.add(vehicle_track)
        stored_tracks.append(vehicle_track)

    db.flush()

    return stored_tracks


def get_tracks_for_session(
    db: Session,
    session_id: uuid.UUID,
    include_duplicates: bool = True,
) -> list[VehicleTrack]:
    """
    Return stored tracks for one session.
    """

    query = (
        select(VehicleTrack)
        .where(
            VehicleTrack.session_id == session_id,
        )
        .order_by(
            VehicleTrack.segment_index.asc(),
            VehicleTrack.first_frame.asc(),
        )
    )

    if not include_duplicates:
        query = query.where(
            VehicleTrack.is_duplicate.is_(False)
        )

    return list(
        db.execute(query).scalars().all()
    )


def get_tracks_for_segment(
    db: Session,
    video_segment_id: uuid.UUID,
) -> list[VehicleTrack]:
    """
    Return all tracks belonging to one video segment.
    """

    return list(
        db.execute(
            select(VehicleTrack)
            .where(
                VehicleTrack.video_segment_id
                == video_segment_id,
            )
            .order_by(
                VehicleTrack.first_frame.asc(),
            )
        ).scalars().all()
    )


def mark_track_as_duplicate(
    db: Session,
    duplicate_track: VehicleTrack,
    canonical_track: VehicleTrack,
) -> None:
    """
    Mark one track as a duplicate of another canonical track.
    """

    if duplicate_track.id == canonical_track.id:
        raise VehicleTrackValidationError(
            "A track cannot be marked as a duplicate of itself."
        )

    if (
        duplicate_track.session_id
        != canonical_track.session_id
    ):
        raise VehicleTrackValidationError(
            "Duplicate tracks must belong to the same session."
        )

    duplicate_track.is_duplicate = True
    duplicate_track.duplicate_of_track_id = (
        canonical_track.id
    )

    db.flush()


def clear_duplicate_status_for_session(
    db: Session,
    session_id: uuid.UUID,
) -> None:
    """
    Reset duplicate metadata before rebuilding cross-segment matches.
    """

    tracks = db.execute(
        select(VehicleTrack).where(
            VehicleTrack.session_id == session_id,
        )
    ).scalars().all()

    for track in tracks:
        track.is_duplicate = False
        track.duplicate_of_track_id = None

    db.flush()
    