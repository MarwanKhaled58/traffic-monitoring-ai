"""
Local file storage utilities.

This module handles saving uploaded video files to local disk.
"""

import uuid
from pathlib import Path

from fastapi import UploadFile


def build_segment_storage_path(
    upload_dir: str,
    session_id: uuid.UUID,
    segment_index: int,
    original_filename: str,
) -> tuple[str, str]:
    """
    Build a safe storage path for a video segment.

    Returns:
        tuple[str, str]: stored filename and full file path.
    """

    original_suffix = Path(original_filename).suffix.lower() or ".mp4"

    stored_filename = f"segment_{segment_index}_{uuid.uuid4()}{original_suffix}"

    session_folder = Path(upload_dir) / str(session_id)
    session_folder.mkdir(parents=True, exist_ok=True)

    file_path = session_folder / stored_filename

    return stored_filename, str(file_path)


def save_upload_file(upload_file: UploadFile, file_path: str) -> int:
    """
    Save uploaded file to local disk.

    Returns:
        int: Saved file size in bytes.
    """

    total_size = 0

    with open(file_path, "wb") as output_file:
        while True:
            chunk = upload_file.file.read(1024 * 1024)

            if not chunk:
                break

            total_size += len(chunk)
            output_file.write(chunk)

    return total_size