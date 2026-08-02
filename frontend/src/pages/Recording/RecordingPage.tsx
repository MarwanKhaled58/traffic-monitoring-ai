import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { APP_CONFIG } from "../../config/appConfig";
import CountingLinePanel from "../../features/counting-line/CountingLinePanel";
import LiveDetectionOverlay from "../../features/live-detection/LiveDetectionOverlay";
import { useCamera } from "../../hooks/useCamera";
import { useMediaRecorder } from "../../hooks/useMediaRecorder";
import { useLiveVehicleDetection } from "../../hooks/useLiveVehicleDetection";
import { sessionService } from "../../services/api/sessionService";
import type { RecordingStatus, UploadStatus } from "../../types/session";

export default function RecordingPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get("sessionId");

  const {
    videoRef,
    streamRef,
    videoDevices,
    selectedDeviceId,
    isLoading: cameraLoading,
    isCameraReady,
    error: cameraError,
    startCamera,
    changeCamera,
    captureFrame,
  } = useCamera();

  const {
    recordedBlob,
    recordedVideoUrl,
    isRecording,
    recordingError,
    startRecording,
    stopRecording,
  } = useMediaRecorder();

  const [currentSegmentNumber, setCurrentSegmentNumber] = useState(1);

  const [lastUploadedSizeBytes, setLastUploadedSizeBytes] = useState<
    number | null
  >(null);

  const [recordingStatus, setRecordingStatus] =
    useState<RecordingStatus>("idle");

  const [uploadStatus, setUploadStatus] =
    useState<UploadStatus>("idle");

  const [firstFrameStatus, setFirstFrameStatus] = useState<
    "idle" | "loading" | "loaded" | "failed"
  >("idle");

  const [firstFrameUrl, setFirstFrameUrl] = useState<string | null>(null);
  const [countingLineSaved, setCountingLineSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isFinishingSegment, setIsFinishingSegment] = useState(false);

  const liveDetectionEnabled =
    isCameraReady &&
    recordingStatus === "recording";

  const {
    detectionResult: liveDetectionResult,
    status: liveDetectionStatus,
    error: liveDetectionError,
  } = useLiveVehicleDetection({
    videoRef,
    enabled: liveDetectionEnabled,
    intervalMilliseconds: 750,
  });

  const totalSegments = 4;
  const segmentDurationMs = APP_CONFIG.segmentDurationMs;

  /*
   * Refs are used for workflow values that must remain immediately current.
   * React state updates are asynchronous, so relying only on state can cause
   * the timer to use an old segment number.
   */
  const segmentTimerRef = useRef<number | null>(null);
  const currentSegmentRef = useRef(1);
  const isStoppingSegmentRef = useRef(false);

  /*
   * A claimed segment is already stopping, uploading, or uploaded.
   * This prevents the timer and manual button from submitting it twice.
   */
  const claimedSegmentsRef = useRef<Set<number>>(new Set());
  const uploadedSegmentsRef = useRef<Set<number>>(new Set());
  const failedSegmentsRef = useRef<Set<number>>(new Set());

  /*
   * Uploads may run while the following segment is recording.
   */
  const uploadPromisesRef = useRef<Map<number, Promise<void>>>(new Map());
  const pendingUploadsRef = useRef(0);

  if (!sessionId) {
    return <p>No session ID found. Please start from the home page.</p>;
  }

  const validSessionId = sessionId;

  function clearSegmentTimer() {
    if (segmentTimerRef.current !== null) {
      window.clearTimeout(segmentTimerRef.current);
      segmentTimerRef.current = null;
    }
  }

  function startSegmentTimer(segmentNumber: number) {
    clearSegmentTimer();

    segmentTimerRef.current = window.setTimeout(() => {
      void handleFinishSegment(segmentNumber);
    }, segmentDurationMs);
  }

  function updateUploadStatusAfterCompletion() {
    if (pendingUploadsRef.current > 0) {
      setUploadStatus("uploading");
      return;
    }

    if (failedSegmentsRef.current.size > 0) {
      setUploadStatus("failed");
      return;
    }

    if (uploadedSegmentsRef.current.size > 0) {
      setUploadStatus("uploaded");
      return;
    }

    setUploadStatus("idle");
  }

  function handleStartRecording() {
    if (!streamRef.current) {
      setError("Camera stream is not available.");
      return;
    }

    currentSegmentRef.current = 1;
    claimedSegmentsRef.current.clear();
    uploadedSegmentsRef.current.clear();
    failedSegmentsRef.current.clear();
    uploadPromisesRef.current.clear();
    pendingUploadsRef.current = 0;

    setCurrentSegmentNumber(1);
    setLastUploadedSizeBytes(null);
    setRecordingStatus("recording");
    setUploadStatus("idle");
    setFirstFrameStatus("idle");
    setFirstFrameUrl(null);
    setCountingLineSaved(false);
    setError(null);

    startRecording(streamRef.current);
    startSegmentTimer(1);
  }

  function captureFirstFrameForDrawing() {
    try {
      setFirstFrameStatus("loading");

      const capturedFrameUrl = captureFrame();

      if (!capturedFrameUrl) {
        throw new Error("Could not capture a frame from the camera.");
      }

      setFirstFrameUrl(capturedFrameUrl);
      setFirstFrameStatus("loaded");
    } catch (caughtError) {
      console.error("First-frame capture failed:", caughtError);

      setFirstFrameStatus("failed");
      setError("Failed to capture the first frame. Please try again.");
    }
  }

  function beginSegmentUpload(
    segmentNumber: number,
    videoBlob: Blob
  ): Promise<void> {
    pendingUploadsRef.current += 1;
    setUploadStatus("uploading");

    const uploadPromise = (async () => {
      try {
        const uploadResponse =
          await sessionService.uploadVideoSegment(
            validSessionId,
            segmentNumber,
            videoBlob
          );

        uploadedSegmentsRef.current.add(segmentNumber);
        failedSegmentsRef.current.delete(segmentNumber);

        setLastUploadedSizeBytes(uploadResponse.sizeBytes);
      } catch (caughtError) {
        console.error(
          `Segment ${segmentNumber} upload failed:`,
          caughtError
        );

        failedSegmentsRef.current.add(segmentNumber);

        setError(
          `Failed to upload Segment ${segmentNumber}. Please try again.`
        );

        throw caughtError;
      } finally {
        pendingUploadsRef.current = Math.max(
          0,
          pendingUploadsRef.current - 1
        );

        uploadPromisesRef.current.delete(segmentNumber);
        updateUploadStatusAfterCompletion();
      }
    })();

    uploadPromisesRef.current.set(segmentNumber, uploadPromise);

    return uploadPromise;
  }

  async function waitForAllActiveUploads() {
    const activeUploads = Array.from(
      uploadPromisesRef.current.values()
    );

    if (activeUploads.length === 0) {
      return;
    }

    await Promise.allSettled(activeUploads);
  }

  async function handleFinishSegment(requestedSegmentNumber?: number) {
    const finishedSegmentNumber =
      requestedSegmentNumber ?? currentSegmentRef.current;

    /*
     * Ignore an old timer callback after the application has already moved
     * to another segment.
     */
    if (finishedSegmentNumber !== currentSegmentRef.current) {
      console.warn(
        `Ignoring stale finish request for Segment ${finishedSegmentNumber}.`
      );
      return;
    }

    /*
     * Prevent timer + manual button from stopping the same recorder together.
     */
    if (isStoppingSegmentRef.current) {
      console.warn("Another segment is already being stopped.");
      return;
    }

    if (claimedSegmentsRef.current.has(finishedSegmentNumber)) {
      console.warn(
        `Segment ${finishedSegmentNumber} has already been handled.`
      );
      return;
    }

    isStoppingSegmentRef.current = true;
    claimedSegmentsRef.current.add(finishedSegmentNumber);

    setIsFinishingSegment(true);
    clearSegmentTimer();
    setError(null);

    try {
      setRecordingStatus("stopped");

      /*
       * stopRecording resolves only when the complete Blob is ready.
       */
      const videoBlob = await stopRecording();

      if (!videoBlob || videoBlob.size === 0) {
        throw new Error(
          `Segment ${finishedSegmentNumber} produced an empty video file.`
        );
      }

      /*
       * Capture the frame while the camera stream is still available.
       */
      if (finishedSegmentNumber === 1) {
        captureFirstFrameForDrawing();
      }

      const hasNextSegment =
        finishedSegmentNumber < totalSegments;

      /*
       * Start the next recording before waiting for the previous upload.
       */
      if (hasNextSegment) {
        const nextSegmentNumber = finishedSegmentNumber + 1;

        currentSegmentRef.current = nextSegmentNumber;
        setCurrentSegmentNumber(nextSegmentNumber);

        startRecording(streamRef.current);
        setRecordingStatus("recording");

        startSegmentTimer(nextSegmentNumber);
      }

      /*
       * Release the recorder lock now. The upload can continue in parallel
       * with the next segment recording.
       */
      isStoppingSegmentRef.current = false;
      setIsFinishingSegment(false);

      const currentUploadPromise = beginSegmentUpload(
        finishedSegmentNumber,
        videoBlob
      );

      if (!hasNextSegment) {
        setRecordingStatus("stopped");

        /*
         * Wait for Segment 4 and any earlier uploads that are still active.
         */
        await Promise.allSettled([
          currentUploadPromise,
          ...Array.from(uploadPromisesRef.current.values()),
        ]);

        await waitForAllActiveUploads();

        const allSegmentsUploaded =
          uploadedSegmentsRef.current.size === totalSegments;

        const anySegmentFailed =
          failedSegmentsRef.current.size > 0;

        if (!allSegmentsUploaded || anySegmentFailed) {
          setUploadStatus("failed");
          setError(
            "One or more segments failed to upload. Results cannot be opened yet."
          );
          return;
        }

        navigate(
          `/results?sessionId=${encodeURIComponent(validSessionId)}`
        );
      }
    } catch (caughtError) {
      console.error(
        `Segment ${finishedSegmentNumber} workflow failed:`,
        caughtError
      );

      /*
       * Remove the claim only when failure happened before upload started.
       * This allows another manual attempt if stopRecording itself failed.
       */
      if (
        !uploadPromisesRef.current.has(finishedSegmentNumber) &&
        !uploadedSegmentsRef.current.has(finishedSegmentNumber)
      ) {
        claimedSegmentsRef.current.delete(finishedSegmentNumber);
      }

      setRecordingStatus("stopped");
      setUploadStatus("failed");

      setError(
        caughtError instanceof Error
          ? caughtError.message
          : `Failed to finish Segment ${finishedSegmentNumber}.`
      );
    } finally {
      isStoppingSegmentRef.current = false;
      setIsFinishingSegment(false);
    }
  }

  useEffect(() => {
    return () => {
      clearSegmentTimer();
    };
  }, []);

  const allSegmentsCompleted =
    uploadedSegmentsRef.current.size === totalSegments &&
    failedSegmentsRef.current.size === 0;

  return (
    <section className="page-card">
      <h1 className="page-title">Recording Session</h1>

      <p>Session ID: {validSessionId}</p>

      <div style={{ marginBottom: "24px" }}>
        <button
          onClick={() => startCamera()}
          disabled={cameraLoading || recordingStatus === "recording"}
        >
          {cameraLoading ? "Opening Camera..." : "Enable Camera"}
        </button>

        {videoDevices.length > 0 && (
          <div style={{ marginTop: "12px" }}>
            <label>
              Camera device:{" "}
              <select
                value={selectedDeviceId}
                disabled={recordingStatus === "recording"}
                onChange={(event) =>
                  changeCamera(event.target.value)
                }
              >
                {videoDevices.map((device, index) => (
                  <option
                    key={device.deviceId}
                    value={device.deviceId}
                  >
                    {device.label || `Camera ${index + 1}`}
                  </option>
                ))}
              </select>
            </label>
          </div>
        )}

        {cameraError && <p>{cameraError}</p>}

        <div style={{ marginTop: "16px" }}>
          <div
            style={{
              position: "relative",
              width: "100%",
              maxWidth: "640px",
              height: "360px",
            }}
          >
            <video
              ref={videoRef}
              autoPlay
              muted
              playsInline
              style={{
                width: "100%",
                height: "100%",
                display: "block",
                borderRadius: "12px",
                border: "1px solid #ccc",
                background: "#111",
                objectFit: "contain",
              }}
            />

            {liveDetectionEnabled && (
              <LiveDetectionOverlay
                videoRef={videoRef}
                detectionResult={liveDetectionResult}
              />
            )}
          </div>
        </div>

        {isCameraReady && (
          <p>Camera connected successfully.</p>
        )}

        {liveDetectionEnabled && (
          <div style={{ marginTop: "12px" }}>
            <p>
              Live detection status: {liveDetectionStatus}
            </p>

            <p>
              Vehicles in latest frame:{" "}
              {liveDetectionResult?.vehicle_count ?? 0}
            </p>

            {liveDetectionError && (
              <p>{liveDetectionError}</p>
            )}
          </div>
        )}
      </div>

      <h2>
        Segment {currentSegmentNumber} of {totalSegments}
      </h2>

      <p>
        Automatic test segment duration:{" "}
        {segmentDurationMs / 1000} seconds
      </p>

      <div className="status-grid">
        <div className="status-item">
          Recording status: {recordingStatus}
        </div>

        <div className="status-item">
          Upload status: {uploadStatus}
        </div>

        <div className="status-item">
          First frame status: {firstFrameStatus}
        </div>

        <div className="status-item">
          Counting line saved:{" "}
          {countingLineSaved ? "yes" : "no"}
        </div>
      </div>

      <p>
        MediaRecorder status:{" "}
        {isRecording ? "recording" : "not recording"}
      </p>

      {recordingError && <p>{recordingError}</p>}

      {recordedBlob && (
        <>
          <p>
            Last recorded segment size:{" "}
            {(recordedBlob.size / 1024 / 1024).toFixed(2)} MB
          </p>

          {recordedVideoUrl && (
            <div style={{ marginTop: "16px" }}>
              <h3>Last Recorded Segment Preview</h3>

              <video
                src={recordedVideoUrl}
                controls
                playsInline
                style={{
                  width: "100%",
                  maxWidth: "640px",
                  height: "360px",
                  display: "block",
                  borderRadius: "12px",
                  border: "1px solid #ccc",
                  background: "#111",
                  objectFit: "contain",
                }}
              />
            </div>
          )}
        </>
      )}

      {lastUploadedSizeBytes !== null && (
        <p>
          Last uploaded segment size:{" "}
          {(lastUploadedSizeBytes / 1024 / 1024).toFixed(2)} MB
        </p>
      )}

      {error && <p>{error}</p>}

      {recordingStatus === "idle" && (
        <button
          onClick={handleStartRecording}
          disabled={!isCameraReady}
        >
          Start Recording
        </button>
      )}

      {recordingStatus === "recording" && (
        <button
          onClick={() => void handleFinishSegment()}
          disabled={isFinishingSegment}
        >
          {isFinishingSegment
            ? "Finishing Segment..."
            : "Finish Current Segment Manually"}
        </button>
      )}

      {firstFrameUrl && !countingLineSaved && (
        <CountingLinePanel
          sessionId={validSessionId}
          firstFrameUrl={firstFrameUrl}
          onLineSaved={() => setCountingLineSaved(true)}
        />
      )}

      {countingLineSaved && (
        <p>Counting line saved successfully.</p>
      )}

      {allSegmentsCompleted && (
        <p>All recording segments completed.</p>
      )}
    </section>
  );
}
