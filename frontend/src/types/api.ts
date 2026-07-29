export interface CreateSessionResponse {
  sessionId: string;
}

export interface UploadSegmentResponse {
  sessionId: string;
  segmentNumber: number;
  status: string;
  sizeBytes: number;
}

export interface FirstFrameResponse {
  sessionId: string;
  firstFrameUrl: string;
}

export interface SaveCountingLineResponse {
  sessionId: string;
  saved: boolean;
}
