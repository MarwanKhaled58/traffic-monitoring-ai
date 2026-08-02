import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type RefObject,
} from "react";

import { detectVehiclesInFrame } from "../services/api/liveDetectionService";
import type { LiveDetectionResponse } from "../types/liveDetection";


export type LiveDetectionStatus =
  | "idle"
  | "detecting"
  | "ready"
  | "failed";


interface UseLiveVehicleDetectionOptions {
  videoRef: RefObject<HTMLVideoElement | null>;
  enabled: boolean;
  intervalMilliseconds?: number;
}


export function useLiveVehicleDetection({
  videoRef,
  enabled,
  intervalMilliseconds = 750,
}: UseLiveVehicleDetectionOptions) {
  const [detectionResult, setDetectionResult] =
    useState<LiveDetectionResponse | null>(null);

  const [status, setStatus] =
    useState<LiveDetectionStatus>("idle");

  const [error, setError] = useState<string | null>(null);

  const requestInProgressRef = useRef(false);
  const abortControllerRef = useRef<AbortController | null>(null);
  const captureCanvasRef = useRef<HTMLCanvasElement | null>(null);


  const captureAndDetect = useCallback(async () => {
    if (!enabled || requestInProgressRef.current) {
      return;
    }

    const video = videoRef.current;

    if (
      !video ||
      video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA ||
      video.videoWidth === 0 ||
      video.videoHeight === 0
    ) {
      return;
    }

    requestInProgressRef.current = true;
    setStatus("detecting");
    setError(null);

    try {
      let captureCanvas = captureCanvasRef.current;

      if (!captureCanvas) {
        captureCanvas = document.createElement("canvas");
        captureCanvasRef.current = captureCanvas;
      }

      const maximumFrameWidth = 640;
      const scale = Math.min(
        1,
        maximumFrameWidth / video.videoWidth,
      );

      captureCanvas.width = Math.max(
        1,
        Math.round(video.videoWidth * scale),
      );

      captureCanvas.height = Math.max(
        1,
        Math.round(video.videoHeight * scale),
      );

      const captureContext = captureCanvas.getContext("2d");

      if (!captureContext) {
        throw new Error(
          "Could not create the live-detection canvas context.",
        );
      }

      captureContext.drawImage(
        video,
        0,
        0,
        captureCanvas.width,
        captureCanvas.height,
      );

      const frameBlob = await new Promise<Blob>(
        (resolve, reject) => {
          captureCanvas.toBlob(
            (createdBlob) => {
              if (!createdBlob) {
                reject(
                  new Error(
                    "Could not create a JPEG live-detection frame.",
                  ),
                );
                return;
              }

              resolve(createdBlob);
            },
            "image/jpeg",
            0.72,
          );
        },
      );

      const abortController = new AbortController();
      abortControllerRef.current = abortController;

      const response = await detectVehiclesInFrame(
        frameBlob,
        abortController.signal,
      );

      setDetectionResult(response);
      setStatus("ready");
    } catch (caughtError) {
      if (
        caughtError instanceof DOMException &&
        caughtError.name === "AbortError"
      ) {
        return;
      }

      console.error(
        "Live vehicle detection failed:",
        caughtError,
      );

      setStatus("failed");
      setError(
        caughtError instanceof Error
          ? caughtError.message
          : "Live vehicle detection failed.",
      );
    } finally {
      requestInProgressRef.current = false;
      abortControllerRef.current = null;
    }
  }, [enabled, videoRef]);


  useEffect(() => {
    if (!enabled) {
      abortControllerRef.current?.abort();
      requestInProgressRef.current = false;

      setDetectionResult(null);
      setStatus("idle");
      setError(null);

      return;
    }

    void captureAndDetect();

    const intervalId = window.setInterval(() => {
      void captureAndDetect();
    }, intervalMilliseconds);

    return () => {
      window.clearInterval(intervalId);
      abortControllerRef.current?.abort();
      requestInProgressRef.current = false;
    };
  }, [
    captureAndDetect,
    enabled,
    intervalMilliseconds,
  ]);


  return {
    detectionResult,
    status,
    error,
  };
}
