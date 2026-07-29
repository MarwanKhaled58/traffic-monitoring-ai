const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

interface Point {
  x: number;
  y: number;
}

interface SaveCountingLineInput {
  start: Point;
  end: Point;
  frameWidth: number;
  frameHeight: number;
  direction: "left_to_right" | "right_to_left" | "top_to_bottom" | "bottom_to_top";
}

export async function saveCountingLineToBackend(
  sessionId: string,
  line: SaveCountingLineInput
) {
  const response = await fetch(
    `${API_BASE_URL}/sessions/${sessionId}/counting-line`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        x1: line.start.x,
        y1: line.start.y,
        x2: line.end.x,
        y2: line.end.y,
        frame_width: line.frameWidth,
        frame_height: line.frameHeight,
        direction: line.direction,
      }),
    }
  );

  if (!response.ok) {
    throw new Error("Failed to save counting line.");
  }

  return response.json();
}
