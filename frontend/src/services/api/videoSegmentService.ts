import type { UploadSegmentResponse } from "../../types/api";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

interface BackendUploadSegmentResponse {
  video_segment: {
    session_id: string;
    segment_index: number;
    file_size_bytes: number;
    status: string;
  };
}

export async function uploadVideoSegmentToBackend(
  sessionId: string,
  segmentNumber: number,
  videoBlob: Blob
): Promise<UploadSegmentResponse> {
  const segmentIndex = segmentNumber;
  const segmentDurationSeconds = 900;

  const formData = new FormData();

  formData.append("segment_index", String(segmentIndex));
  formData.append(
    "segment_start_time_seconds",
    String((segmentIndex - 1) * segmentDurationSeconds)
  );
  formData.append(
    "segment_end_time_seconds",
    String(segmentIndex * segmentDurationSeconds)
  );
  formData.append(
    "file",
    videoBlob,
    `session-${sessionId}-segment-${segmentNumber}.webm`
  );

  const response = await fetch(
    `${API_BASE_URL}/sessions/${sessionId}/video-segments`,
    {
      method: "POST",
      body: formData,
    }
  );

  if (!response.ok) {
    throw new Error("Failed to upload video segment.");
  }

  const data: BackendUploadSegmentResponse = await response.json();

  return {
    sessionId: data.video_segment.session_id,
    segmentNumber: data.video_segment.segment_index,
    status: data.video_segment.status,
    sizeBytes: data.video_segment.file_size_bytes,
  };
}
