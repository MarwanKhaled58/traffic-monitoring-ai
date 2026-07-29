export async function createSession() {
  await delay(500);

  return {
    sessionId: crypto.randomUUID(),
  };
}

export async function uploadVideoSegment(
  sessionId: string,
  segmentNumber: number,
  videoBlob: Blob
) {
  await delay(1000);

  return {
    sessionId,
    segmentNumber,
    status: "uploaded",
    sizeBytes: videoBlob.size,
  };
}

export async function getFirstFrame(sessionId: string) {
  await delay(500);

  return {
    sessionId,
    firstFrameUrl: "/placeholder-first-frame.jpg",
  };
}

export async function saveCountingLine(sessionId: string, line: unknown) {
  await delay(500);

  return {
    sessionId,
    saved: true,
    line,
  };
}

function delay(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
