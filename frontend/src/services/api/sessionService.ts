import { getFirstFrame } from "../mock/sessionMockService";

import { saveCountingLineToBackend } from "./countingLineService";
import { createSessionOnBackend } from "./realSessionService";
import { uploadVideoSegmentToBackend } from "./videoSegmentService";

export const sessionService = {
  createSession: createSessionOnBackend,
  uploadVideoSegment: uploadVideoSegmentToBackend,
  getFirstFrame,
  saveCountingLine: saveCountingLineToBackend,
};
