import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { sessionService } from "../../services/api/sessionService";

interface Point {
  x: number;
  y: number;
}

export default function DrawLinePage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const sessionId = searchParams.get("sessionId");
  const firstFrameUrl = searchParams.get("firstFrameUrl");

  const [startPoint, setStartPoint] = useState<Point | null>(null);
  const [endPoint, setEndPoint] = useState<Point | null>(null);
  const [saveStatus, setSaveStatus] = useState<
    "idle" | "saving" | "saved" | "failed"
  >("idle");

  if (!sessionId || !firstFrameUrl) {
    return <p>Missing session or first frame data.</p>;
  }

  const validSessionId = sessionId;

  function handleFrameClick(event: React.MouseEvent<HTMLDivElement>) {
    const rect = event.currentTarget.getBoundingClientRect();

    const point: Point = {
      x: Math.round(event.clientX - rect.left),
      y: Math.round(event.clientY - rect.top),
    };

    if (!startPoint || (startPoint && endPoint)) {
      setStartPoint(point);
      setEndPoint(null);
      setSaveStatus("idle");
      return;
    }

    setEndPoint(point);
  }

  async function handleSaveLine() {
    if (!startPoint || !endPoint) {
      return;
    }

    try {
      setSaveStatus("saving");

      await sessionService.saveCountingLine(validSessionId, {
  start: startPoint,
  end: endPoint,
  frameWidth: 640,
  frameHeight: 360,
  direction: "left_to_right",
});

      setSaveStatus("saved");

      navigate(`/processing?sessionId=${validSessionId}`);
    } catch {
      setSaveStatus("failed");
    }
  }

  return (
    <section className="page-card">
      <h1 className="page-title">Draw Counting Line</h1>

      <p>Session ID: {validSessionId}</p>

      <p className="page-description">
        Click once to set the start point, then click again to set the end
        point.
      </p>

      <div onClick={handleFrameClick} className="frame-box">
        <img
          src={firstFrameUrl}
          alt="First frame"
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            display: "block",
          }}
        />

        {startPoint && (
          <div
            style={{
              position: "absolute",
              left: startPoint.x - 5,
              top: startPoint.y - 5,
              width: 10,
              height: 10,
              borderRadius: "50%",
              background: "blue",
            }}
          />
        )}

        {endPoint && (
          <div
            style={{
              position: "absolute",
              left: endPoint.x - 5,
              top: endPoint.y - 5,
              width: 10,
              height: 10,
              borderRadius: "50%",
              background: "red",
            }}
          />
        )}

        {startPoint && endPoint && (
          <svg
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              pointerEvents: "none",
            }}
          >
            <line
              x1={startPoint.x}
              y1={startPoint.y}
              x2={endPoint.x}
              y2={endPoint.y}
              stroke="green"
              strokeWidth="4"
            />
          </svg>
        )}
      </div>

      <p>
        Start: {startPoint ? `${startPoint.x}, ${startPoint.y}` : "not set"}
      </p>

      <p>End: {endPoint ? `${endPoint.x}, ${endPoint.y}` : "not set"}</p>

      <button onClick={handleSaveLine} disabled={!startPoint || !endPoint}>
        Save Counting Line
      </button>

      <p>Save status: {saveStatus}</p>
    </section>
  );
}
