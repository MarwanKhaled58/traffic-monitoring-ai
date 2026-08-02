import {
  useCallback,
  useEffect,
  useRef,
  type RefObject,
} from "react";

import type {
  LiveDetectionResponse,
  LiveVehicleDetection,
} from "../../types/liveDetection";


interface LiveDetectionOverlayProps {
  videoRef: RefObject<HTMLVideoElement | null>;
  detectionResult: LiveDetectionResponse | null;
}


export default function LiveDetectionOverlay({
  videoRef,
  detectionResult,
}: LiveDetectionOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);


  const drawDetection = useCallback(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!video || !canvas) {
      return;
    }

    const displayWidth = video.clientWidth;
    const displayHeight = video.clientHeight;

    if (displayWidth <= 0 || displayHeight <= 0) {
      return;
    }

    const devicePixelRatio = window.devicePixelRatio || 1;

    canvas.width = Math.round(
      displayWidth * devicePixelRatio,
    );

    canvas.height = Math.round(
      displayHeight * devicePixelRatio,
    );

    const context = canvas.getContext("2d");

    if (!context) {
      return;
    }

    const drawingContext = context;

    drawingContext.setTransform(
      devicePixelRatio,
      0,
      0,
      devicePixelRatio,
      0,
      0,
    );

    drawingContext.clearRect(
      0,
      0,
      displayWidth,
      displayHeight,
    );

    if (
      !detectionResult ||
      detectionResult.frame_width <= 0 ||
      detectionResult.frame_height <= 0
    ) {
      return;
    }

    /*
     * The camera preview uses object-fit: contain. Calculate the exact
     * visible video area so bounding boxes remain aligned when letterboxing
     * appears above, below, or beside the video.
     */
    const contentScale = Math.min(
      displayWidth / detectionResult.frame_width,
      displayHeight / detectionResult.frame_height,
    );

    const contentWidth =
      detectionResult.frame_width * contentScale;

    const contentHeight =
      detectionResult.frame_height * contentScale;

    const horizontalOffset =
      (displayWidth - contentWidth) / 2;

    const verticalOffset =
      (displayHeight - contentHeight) / 2;

    const lineWidth = Math.max(
      2,
      displayWidth / 260,
    );

    const fontSize = Math.max(
      12,
      Math.min(18, displayWidth / 28),
    );

    function drawBoundingBox(
      detection: LiveVehicleDetection,
    ) {
      const x =
        horizontalOffset +
        detection.x1 * contentScale;

      const y =
        verticalOffset +
        detection.y1 * contentScale;

      const width =
        (detection.x2 - detection.x1) *
        contentScale;

      const height =
        (detection.y2 - detection.y1) *
        contentScale;

      drawingContext.strokeStyle = "#22c55e";
      drawingContext.lineWidth = lineWidth;

      drawingContext.strokeRect(
        x,
        y,
        width,
        height,
      );

      const confidencePercentage = Math.round(
        detection.confidence * 100,
      );

      const label =
        `${detection.vehicle_class} ` +
        `${confidencePercentage}%`;

      drawingContext.font =
        `600 ${fontSize}px Arial, sans-serif`;

      const textMetrics =
        drawingContext.measureText(label);

      const labelPadding = 5;
      const labelHeight =
        fontSize + labelPadding * 2;

      const labelWidth =
        textMetrics.width +
        labelPadding * 2;

      const labelY = Math.max(
        0,
        y - labelHeight,
      );

      drawingContext.fillStyle = "#22c55e";

      drawingContext.fillRect(
        x,
        labelY,
        labelWidth,
        labelHeight,
      );

      drawingContext.fillStyle = "#052e16";
      drawingContext.textBaseline = "top";

      drawingContext.fillText(
        label,
        x + labelPadding,
        labelY + labelPadding,
      );
    }

    detectionResult.detections.forEach(
      drawBoundingBox,
    );
  }, [
    detectionResult,
    videoRef,
  ]);


  useEffect(() => {
    const video = videoRef.current;

    if (!video) {
      return;
    }

    drawDetection();

    const resizeObserver = new ResizeObserver(() => {
      drawDetection();
    });

    resizeObserver.observe(video);

    window.addEventListener(
      "orientationchange",
      drawDetection,
    );

    return () => {
      resizeObserver.disconnect();

      window.removeEventListener(
        "orientationchange",
        drawDetection,
      );
    };
  }, [
    drawDetection,
    videoRef,
  ]);


  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
        zIndex: 2,
      }}
    />
  );
}
