import { useEffect, useRef, useState } from "react";

export function useMediaRecorder() {
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const stopResolverRef = useRef<((blob: Blob) => void) | null>(null);

  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordedVideoUrl, setRecordedVideoUrl] = useState<string | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingError, setRecordingError] = useState<string | null>(null);

  function startRecording(stream: MediaStream | null) {
    if (!stream) {
      setRecordingError("No camera stream available.");
      return;
    }

    try {
      chunksRef.current = [];
      setRecordedBlob(null);

      if (recordedVideoUrl) {
        URL.revokeObjectURL(recordedVideoUrl);
        setRecordedVideoUrl(null);
      }

      setRecordingError(null);

      const recorder = new MediaRecorder(stream, {
        mimeType: "video/webm",
      });

      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, {
          type: "video/webm",
        });

        const videoUrl = URL.createObjectURL(blob);

        setRecordedBlob(blob);
        setRecordedVideoUrl(videoUrl);
        setIsRecording(false);

        stopResolverRef.current?.(blob);
        stopResolverRef.current = null;
      };

      recorder.start();
      setIsRecording(true);
    } catch {
      setRecordingError("Failed to start recording.");
    }
  }

  function stopRecording(): Promise<Blob> {
    return new Promise((resolve, reject) => {
      const recorder = mediaRecorderRef.current;

      if (!recorder || recorder.state === "inactive") {
        reject(new Error("No active recording found."));
        return;
      }

      stopResolverRef.current = resolve;
      recorder.stop();
    });
  }

  useEffect(() => {
    return () => {
      if (recordedVideoUrl) {
        URL.revokeObjectURL(recordedVideoUrl);
      }
    };
  }, [recordedVideoUrl]);

  return {
    recordedBlob,
    recordedVideoUrl,
    isRecording,
    recordingError,
    startRecording,
    stopRecording,
  };
}
