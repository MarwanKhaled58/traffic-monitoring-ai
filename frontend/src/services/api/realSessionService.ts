import type { CreateSessionResponse } from "../../types/api";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

interface BackendCreateSessionResponse {
  id: string;
}

export async function createSessionOnBackend(): Promise<CreateSessionResponse> {
  const response = await fetch(`${API_BASE_URL}/sessions/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      project_name: "Traffic Monitoring Session",
      description: "Frontend-created monitoring session",
      recording_mode: "segmented",
      processing_strategy: "process_on_upload",
      total_duration_seconds: 3600,
      segment_duration_seconds: 900,
      expected_segments_count: 4,
      boundary_overlap_seconds: 5,
      boundary_policy: "overlap_and_ignore_boundary",
    }),
  });

  if (!response.ok) {
    throw new Error("Failed to create session.");
  }

  const data: BackendCreateSessionResponse = await response.json();

  return {
    sessionId: data.id,
  };
}