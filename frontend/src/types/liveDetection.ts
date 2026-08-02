export interface LiveVehicleDetection {
  vehicle_class: string;
  confidence: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface LiveDetectionResponse {
  frame_width: number;
  frame_height: number;
  vehicle_count: number;
  detections: LiveVehicleDetection[];
}
