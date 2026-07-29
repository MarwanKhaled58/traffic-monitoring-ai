import {
  useRef,
  useState,
  type MouseEvent,
  type SyntheticEvent,
} from "react";

import { sessionService } from "../../services/api/sessionService";

interface Point {
  x: number;
  y: number;
}

type CountingDirection =
  | "left_to_right"
  | "right_to_left"
  | "top_to_bottom"
  | "bottom_to_top";

interface CountingLinePanelProps {
  sessionId: string;
  firstFrameUrl: string;
  onLineSaved: () => void;
}

export default function CountingLinePanel({
  sessionId,
  firstFrameUrl,
  onLineSaved,
}: CountingLinePanelProps) {
  const imageRef = useRef<HTMLImageElement | null>(null);

  /*
   * The points are stored in the original image coordinate system,
   * not in CSS/display coordinates.
   */
  const [startPoint, setStartPoint] = useState<Point | null>(null);
  const [endPoint, setEndPoint] = useState<Point | null>(null);

  const [frameSize, setFrameSize] = useState({
    width: 0,
    height: 0,
  });

  const [direction, setDirection] =
    useState<CountingDirection>("left_to_right");

  const [saveStatus, setSaveStatus] = useState<
    "idle" | "saving" | "saved" | "failed"
  >("idle");

  const [error, setError] = useState<string | null>(null);

  function handleImageLoad(
    event: SyntheticEvent<HTMLImageElement>
  ) {
    const image = event.currentTarget;

    if (image.naturalWidth <= 0 || image.naturalHeight <= 0) {
      setError("Could not determine the captured frame dimensions.");
      return;
    }

    setFrameSize({
      width: image.naturalWidth,
      height: image.naturalHeight,
    });

    setError(null);
  }

  function convertClickToNaturalPoint(
    event: MouseEvent<HTMLImageElement>
  ): Point | null {
    const image = event.currentTarget;
    const rect = image.getBoundingClientRect();

    if (
      image.naturalWidth <= 0 ||
      image.naturalHeight <= 0 ||
      rect.width <= 0 ||
      rect.height <= 0
    ) {
      return null;
    }

    const localX = event.clientX - rect.left;
    const localY = event.clientY - rect.top;

    const scaleX = image.naturalWidth / rect.width;
    const scaleY = image.naturalHeight / rect.height;

    const naturalX = Math.round(localX * scaleX);
    const naturalY = Math.round(localY * scaleY);

    return {
      x: Math.max(
        0,
        Math.min(image.naturalWidth - 1, naturalX)
      ),
      y: Math.max(
        0,
        Math.min(image.naturalHeight - 1, naturalY)
      ),
    };
  }

  function handleFrameClick(
    event: MouseEvent<HTMLImageElement>
  ) {
    const point = convertClickToNaturalPoint(event);

    if (!point) {
      setError("Could not calculate the selected frame position.");
      return;
    }

    setError(null);
    setSaveStatus("idle");

    /*
     * First click creates the start point.
     * A third click resets the previous line and starts a new one.
     */
    if (!startPoint || endPoint) {
      setStartPoint(point);
      setEndPoint(null);
      return;
    }

    setEndPoint(point);
  }

  function handleDirectionChange(
    event: React.ChangeEvent<HTMLSelectElement>
  ) {
    setDirection(event.target.value as CountingDirection);
    setSaveStatus("idle");
  }

  async function handleSaveLine() {
    if (!startPoint || !endPoint) {
      setError("Select both the start and end points.");
      return;
    }

    if (frameSize.width <= 0 || frameSize.height <= 0) {
      setError("The captured frame dimensions are unavailable.");
      return;
    }

    if (
      startPoint.x === endPoint.x &&
      startPoint.y === endPoint.y
    ) {
      setError("The counting line must have a visible length.");
      return;
    }

    try {
      setSaveStatus("saving");
      setError(null);

      await sessionService.saveCountingLine(sessionId, {
        start: startPoint,
        end: endPoint,
        frameWidth: frameSize.width,
        frameHeight: frameSize.height,
        direction,
      });

      setSaveStatus("saved");
      onLineSaved();
    } catch (caughtError) {
      console.error("Counting-line save failed:", caughtError);

      setSaveStatus("failed");
      setError("Failed to save the counting line.");
    }
  }

  function handleResetLine() {
    setStartPoint(null);
    setEndPoint(null);
    setSaveStatus("idle");
    setError(null);
  }

  const canSave =
    startPoint !== null &&
    endPoint !== null &&
    frameSize.width > 0 &&
    frameSize.height > 0 &&
    saveStatus !== "saving";

  return (
    <section style={{ marginTop: "32px" }}>
      <h2>Draw Counting Line</h2>

      <p className="page-description">
        Recording continues while you draw the counting line. Click once
        to set the start point, then click again to set the end point.
      </p>

      <div style={{ marginBottom: "12px" }}>
        <label>
          Counting direction:{" "}
          <select
            value={direction}
            onChange={handleDirectionChange}
            disabled={saveStatus === "saving"}
          >
            <option value="left_to_right">
              Left to Right
            </option>

            <option value="right_to_left">
              Right to Left
            </option>

            <option value="top_to_bottom">
              Top to Bottom
            </option>

            <option value="bottom_to_top">
              Bottom to Top
            </option>
          </select>
        </label>
      </div>

      <div
        style={{
          position: "relative",
          width: "100%",
          maxWidth: "640px",
          overflow: "hidden",
          border: "2px solid #334155",
          borderRadius: "16px",
          background: "#111",
        }}
      >
        <img
          ref={imageRef}
          src={firstFrameUrl}
          alt="First captured video frame"
          onLoad={handleImageLoad}
          onClick={handleFrameClick}
          draggable={false}
          style={{
            width: "100%",
            height: "auto",
            display: "block",
            cursor: "crosshair",
            userSelect: "none",
            touchAction: "manipulation",
          }}
        />

        {frameSize.width > 0 && frameSize.height > 0 && (
          <svg
            viewBox={`0 0 ${frameSize.width} ${frameSize.height}`}
            preserveAspectRatio="none"
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              pointerEvents: "none",
            }}
            aria-hidden="true"
          >
            {startPoint && endPoint && (
              <line
                x1={startPoint.x}
                y1={startPoint.y}
                x2={endPoint.x}
                y2={endPoint.y}
                stroke="lime"
                strokeWidth={Math.max(
                  4,
                  frameSize.width / 120
                )}
                strokeLinecap="round"
              />
            )}

            {startPoint && (
              <circle
                cx={startPoint.x}
                cy={startPoint.y}
                r={Math.max(6, frameSize.width / 80)}
                fill="blue"
                stroke="white"
                strokeWidth={Math.max(
                  2,
                  frameSize.width / 320
                )}
              />
            )}

            {endPoint && (
              <circle
                cx={endPoint.x}
                cy={endPoint.y}
                r={Math.max(6, frameSize.width / 80)}
                fill="red"
                stroke="white"
                strokeWidth={Math.max(
                  2,
                  frameSize.width / 320
                )}
              />
            )}
          </svg>
        )}
      </div>

      <p>
        Frame dimensions:{" "}
        {frameSize.width > 0 && frameSize.height > 0
          ? `${frameSize.width} × ${frameSize.height}`
          : "loading"}
      </p>

      <p>
        Start:{" "}
        {startPoint
          ? `${startPoint.x}, ${startPoint.y}`
          : "not set"}
      </p>

      <p>
        End:{" "}
        {endPoint
          ? `${endPoint.x}, ${endPoint.y}`
          : "not set"}
      </p>

      <div
        style={{
          display: "flex",
          gap: "12px",
          flexWrap: "wrap",
        }}
      >
        <button
          type="button"
          onClick={handleSaveLine}
          disabled={!canSave}
        >
          {saveStatus === "saving"
            ? "Saving..."
            : "Save Counting Line"}
        </button>

        <button
          type="button"
          onClick={handleResetLine}
          disabled={
            (!startPoint && !endPoint) ||
            saveStatus === "saving"
          }
        >
          Reset Line
        </button>
      </div>

      <p>Save status: {saveStatus}</p>

      {error && <p>{error}</p>}
    </section>
  );
}
