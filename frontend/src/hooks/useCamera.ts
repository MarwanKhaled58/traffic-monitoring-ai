import { useEffect, useRef, useState } from "react";

export function useCamera() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [videoDevices, setVideoDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState("");

  const [isLoading, setIsLoading] = useState(false);
  const [isCameraReady, setIsCameraReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadVideoDevices() {
    if (!navigator.mediaDevices?.enumerateDevices) {
      throw new Error("Camera device enumeration is not supported.");
    }

    const devices = await navigator.mediaDevices.enumerateDevices();

    const cameras = devices.filter(
      (device) => device.kind === "videoinput"
    );

    setVideoDevices(cameras);

    setSelectedDeviceId((currentDeviceId) => {
      if (currentDeviceId) {
        return currentDeviceId;
      }

      return cameras[0]?.deviceId ?? "";
    });
  }

  function stopCamera() {
    streamRef.current?.getTracks().forEach((track) => {
      track.stop();
    });

    streamRef.current = null;

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setIsCameraReady(false);
  }

  async function requestCameraStream(
    deviceId?: string
  ): Promise<MediaStream> {
    /*
     * Use the selected physical camera when available.
     * If there is no selected device, prefer the rear camera on mobile.
     */
    const videoConstraints: MediaTrackConstraints = deviceId
      ? {
          deviceId: { exact: deviceId },
         width: { ideal: 640 },
height: { ideal: 360 },
frameRate: { ideal: 24, max: 30 },
        }
      : {
          facingMode: { ideal: "environment" },
          width: { ideal: 640 },
height: { ideal: 360 },
frameRate: { ideal: 24, max: 30 },
        };

    try {
      return await navigator.mediaDevices.getUserMedia({
        video: videoConstraints,
        audio: false,
      });
    } catch (cameraRequestError) {
      /*
       * Some mobile browsers reject an exact device ID or an unsupported
       * resolution. Retry using basic video constraints.
       */
      console.warn(
        "Preferred camera request failed. Retrying with basic constraints.",
        cameraRequestError
      );

      return navigator.mediaDevices.getUserMedia({
        video: true,
        audio: false,
      });
    }
  }

  async function attachStreamToVideo(stream: MediaStream) {
    const video = videoRef.current;

    if (!video) {
      throw new Error("Video element was not found.");
    }

    video.srcObject = stream;
    video.muted = true;
    video.autoplay = true;
    video.playsInline = true;

    await new Promise<void>((resolve, reject) => {
      const handleLoadedMetadata = async () => {
        try {
          await video.play();
          resolve();
        } catch (playError) {
          reject(playError);
        }
      };

      video.addEventListener(
        "loadedmetadata",
        handleLoadedMetadata,
        { once: true }
      );

      video.addEventListener(
        "error",
        () => {
          reject(new Error("The camera preview could not be loaded."));
        },
        { once: true }
      );

      /*
       * Safari may already have loaded the metadata before the event
       * listener is attached.
       */
      if (video.readyState >= HTMLMediaElement.HAVE_METADATA) {
        handleLoadedMetadata();
      }
    });

    if (video.videoWidth === 0 || video.videoHeight === 0) {
      throw new Error("Camera opened but produced no visible video frames.");
    }
  }

  async function startCamera(deviceId?: string) {
    try {
      setIsLoading(true);
      setError(null);

      console.log("Secure context:", window.isSecureContext);
      console.log("Current origin:", window.location.origin);

      if (!window.isSecureContext) {
        throw new Error(
          "The camera requires a trusted HTTPS connection."
        );
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          "Camera access is not supported in this browser or security context."
        );
      }

      stopCamera();

      const activeDeviceId = deviceId || selectedDeviceId || undefined;

      console.log("Requesting camera:", activeDeviceId ?? "default camera");

      const stream = await requestCameraStream(activeDeviceId);

      streamRef.current = stream;

      console.log(
        "Camera tracks:",
        stream.getVideoTracks().map((track) => ({
          label: track.label,
          readyState: track.readyState,
          settings: track.getSettings(),
        }))
      );

      await attachStreamToVideo(stream);

      setIsCameraReady(true);

      /*
       * Device labels are normally available only after the user grants
       * camera permission.
       */
      await loadVideoDevices();
    } catch (caughtError) {
      console.error("Camera error:", caughtError);

      stopCamera();

      if (caughtError instanceof DOMException) {
        setError(
          `Camera error: ${caughtError.name} — ${
            caughtError.message || "No additional message"
          }. Secure context: ${window.isSecureContext}`
        );
      } else if (caughtError instanceof Error) {
        setError(
          `${caughtError.message} Secure context: ${window.isSecureContext}`
        );
      } else {
        setError(
          `Unknown camera error. Secure context: ${window.isSecureContext}`
        );
      }
    } finally {
      setIsLoading(false);
    }
  }

  async function changeCamera(deviceId: string) {
    setSelectedDeviceId(deviceId);
    await startCamera(deviceId);
  }

  function captureFrame(): string | null {
    const video = videoRef.current;

    if (
      !video ||
      video.videoWidth === 0 ||
      video.videoHeight === 0
    ) {
      return null;
    }

    const canvas = document.createElement("canvas");

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");

    if (!context) {
      return null;
    }

    context.drawImage(
      video,
      0,
      0,
      canvas.width,
      canvas.height
    );

    return canvas.toDataURL("image/jpeg", 0.9);
  }

  useEffect(() => {
    /*
     * Enumerating before permission is allowed, but labels may be blank.
     * Failure here should not stop the user from pressing Enable Camera.
     */
    loadVideoDevices().catch((deviceError) => {
      console.warn(
        "Could not enumerate cameras before permission:",
        deviceError
      );
    });

    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  return {
    videoRef,
    streamRef,
    videoDevices,
    selectedDeviceId,
    isLoading,
    isCameraReady,
    error,
    startCamera,
    changeCamera,
    captureFrame,
    stopCamera,
  };
}

