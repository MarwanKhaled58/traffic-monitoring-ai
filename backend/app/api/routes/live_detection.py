"""
Live vehicle-detection API routes.

These endpoints analyze temporary camera-preview frames and return
vehicle bounding boxes without storing the frame.
"""

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.ai.live_vehicle_detector import detect_vehicles_in_jpeg


router = APIRouter()


@router.post(
    "/frame",
    status_code=status.HTTP_200_OK,
)
async def detect_live_frame(
    file: UploadFile = File(...),
) -> dict:
    """
    Detect vehicles in one JPEG preview frame.
    """

    if file.content_type not in {
        "image/jpeg",
        "image/jpg",
    }:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="The live-detection frame must be a JPEG image.",
        )

    try:
        jpeg_bytes = await file.read()

        return detect_vehicles_in_jpeg(
            jpeg_bytes=jpeg_bytes,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception as error:
        print(
            "LIVE DETECTION FAILED:",
            {
                "error": str(error),
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Live vehicle detection failed.",
        ) from error

    finally:
        await file.close()
