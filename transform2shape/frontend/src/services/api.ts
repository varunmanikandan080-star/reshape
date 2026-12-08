import type {
  GenerateRequest,
  GenerateResponse,
  HistoryItem,
  JobStatusResponse,
  ModelMetadata,
  SystemCapabilities,
  UploadImageResponse,
} from "../types/generation";

const API_BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export function resolveApiUrl(path: string | null | undefined): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      message = err.message || err.detail || message;
    } catch {
      // ignore json parse failure
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export async function getCapabilities(): Promise<SystemCapabilities> {
  const res = await fetch(`${API_BASE}/api/capabilities`);
  return handleResponse<SystemCapabilities>(res);
}

export async function uploadImage(file: File): Promise<UploadImageResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/upload`, {
    method: "POST",
    body: form,
  });
  return handleResponse<UploadImageResponse>(res);
}

export async function uploadImages(files: File[]): Promise<UploadImageResponse[]> {
  const form = new FormData();
  files.forEach((file) => form.append("files", file));
  const res = await fetch(`${API_BASE}/api/upload/multiple`, {
    method: "POST",
    body: form,
  });
  const data = await handleResponse<{ images: UploadImageResponse[]; count: number }>(res);
  return data.images;
}

export async function previewPreprocess(
  imageId: string,
  removeBackground: boolean
): Promise<{ image_id: string; processed_preview_url: string; warning: string | null }> {
  const res = await fetch(
    `${API_BASE}/api/uploads/${imageId}/preview-preprocess?remove_background=${removeBackground}`,
    { method: "POST" }
  );
  return handleResponse(res);
}

export async function startGeneration(payload: GenerateRequest): Promise<GenerateResponse> {
  const res = await fetch(`${API_BASE}/api/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse<GenerateResponse>(res);
}

export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  const res = await fetch(`${API_BASE}/api/status/${jobId}`);
  return handleResponse<JobStatusResponse>(res);
}

export async function getModelMetadata(modelId: string): Promise<ModelMetadata> {
  const res = await fetch(`${API_BASE}/api/models/${modelId}`);
  return handleResponse<ModelMetadata>(res);
}

export async function getModelHistory(): Promise<{ items: HistoryItem[]; total: number }> {
  const res = await fetch(`${API_BASE}/api/models/history`);
  return handleResponse<{ items: HistoryItem[]; total: number }>(res);
}

export async function deleteModel(modelId: string): Promise<{ deleted: boolean; model_id: string }> {
  const res = await fetch(`${API_BASE}/api/models/${modelId}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export function getExportUrl(modelId: string, format: "glb" | "obj" | "stl"): string {
  return `${API_BASE}/api/export/${modelId}/${format}`;
}
