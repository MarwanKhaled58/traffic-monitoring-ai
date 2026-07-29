export type RecordingStatus = "idle" | "recording" | "stopped";

export type UploadStatus = "idle" | "uploading" | "uploaded" | "failed";

export interface SessionState {
  sessionId: string | null;

  currentSegmentNumber: number;

  totalSegments: number;

  recordingStatus: RecordingStatus;

  uploadStatus: UploadStatus;

  firstFrameLoaded: boolean;

  countingLineSaved: boolean;
}
