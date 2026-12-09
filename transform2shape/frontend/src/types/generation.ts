export type JobStatus =
  | "QUEUED"
  | "PREPROCESSING"
  | "GENERATING"
  | "POSTPROCESSING"
  | "COMPLETED"
  | "FAILED";

export type QualityPreset = "draft" | "standard" | "high";

export type ViewMode = "textured" | "solid" | "wireframe";

export interface UploadImageResponse {
  image_id: string;
  filename: string;
  mime_type: string;
  file_size: number;
  width: number;
  height: number;
  warnings: string[];
  preview_url: string;
}

export interface GenerateRequest {
  image_id?: string;
  image_ids?: string[];
  text_prompt?: string;
  model_name?: string;
  remove_background: boolean;
  quality_preset: QualityPreset;
  demo_mode: boolean;
  demo_sample_id?: string;
}

export interface GenerateResponse {
  job_id: string;
  status: JobStatus;
  current_stage: string;
  is_demo: boolean;
}

export interface JobStatusResponse {
  job_id: string;
  status: JobStatus;
  current_stage: string;
  is_demo: boolean;
  model_id: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface NormalizedDimensions {
  x: number;
  y: number;
  z: number;
  unit_label: string;
}

export interface ModelMetadata {
  id: string;
  job_id: string;
  model_name: string;
  texture_available: boolean;
  polygon_count: number;
  vertex_count: number;
  file_size: number;
  validation_status: string;
  validation_details: {
    is_watertight?: boolean;
    is_winding_consistent?: boolean;
    has_open_boundaries?: boolean;
    print_ready_guaranteed?: boolean;
    geometry_checks?: {
      finite_vertices?: boolean;
      nonempty_surface?: boolean;
      watertight?: boolean;
      winding_consistent?: boolean;
    };
    accuracy?: {
      measured?: boolean;
      reason?: string;
    };
    warnings?: string[];
  };
  normalized_dimensions: NormalizedDimensions;
  is_demo: boolean;
  preview_url: string;
  original_image_url: string | null;
  processed_image_url: string | null;
  created_at: string;
}

export interface HistoryItem {
  id: string;
  job_id: string;
  model_name: string;
  status: string;
  texture_available: boolean;
  polygon_count: number;
  vertex_count: number;
  file_size: number;
  validation_status: string;
  is_demo: boolean;
  preview_url: string;
  original_image_url: string | null;
  created_at: string;
}

export interface SystemCapabilities {
  device_configured: string;
  device_active: string;
  cuda_available: boolean;
  gpu_name: string | null;
  triposr_available: boolean;
  triposr_status_message: string;
  blip3d_available?: boolean;
  blip3d_status_message?: string;
  sf3d_available?: boolean;
  sf3d_status_message?: string;
  active_reconstruction_backend?: string;
  text_to_3d_available?: boolean;
  text_to_3d_status_message?: string;
  multiview_available?: boolean;
  rembg_available: boolean;
  demo_mode_fallback: boolean;
  supported_export_formats: string[];
}
