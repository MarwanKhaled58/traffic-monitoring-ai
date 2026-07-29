const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export interface SessionResultsResponse {
  session_id: string;
  total_count: number;
  counts_by_class: Record<string, number>;
  events: unknown[];
}

export async function getSessionResultsFromBackend(
  sessionId: string
): Promise<SessionResultsResponse> {
  const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/results`);

  if (!response.ok) {
    throw new Error("Failed to load session results.");
  }

  return response.json();
}