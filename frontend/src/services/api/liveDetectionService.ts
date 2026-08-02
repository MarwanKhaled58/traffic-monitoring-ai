import type { LiveDetectionResponse } from "../../types/liveDetection";


const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";


export async function detectVehiclesInFrame(
  frameBlob: Blob,
  abortSignal?: AbortSignal,
): Promise<LiveDetectionResponse> {
  const formData = new FormData();

  formData.append(
    "file",
    frameBlob,
    "live-camera-frame.jpg",
  );

  const response = await fetch(
    `${API_BASE_URL}/live-detection/frame`,
    {
      method: "POST",
      body: formData,
      signal: abortSignal,
    },
  );

  if (!response.ok) {
    let errorMessage =
      `Live vehicle detection failed with status ${response.status}.`;

    try {
      const errorResponse = await response.json() as {
        detail?: string;
      };

      if (errorResponse.detail) {
        errorMessage = errorResponse.detail;
      }
    } catch {
      // Keep the HTTP status message when no JSON error body is available.
    }

    throw new Error(errorMessage);
  }

  return response.json() as Promise<LiveDetectionResponse>;
}
