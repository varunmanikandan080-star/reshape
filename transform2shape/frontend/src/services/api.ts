import type {
  GenerateRequest,
  GenerateResponse,
  HistoryItem,
  JobStatusResponse,
  ModelMetadata,
  SystemCapabilities,
  UploadImageResponse,
} from "../types/generation";
import { getSupabaseClient } from "./supabase";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

async function apiFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  const { data, error } = await getSupabaseClient().auth.getSession();
  if (error) throw error;

  const headers = new Headers(init.headers);
  if (data.session?.access_token) {
    headers.set("Authorization", `Bearer ${data.session.access_token}`);
  }
  return fetch(input, { ...init, headers });
}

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
  const res = await apiFetch(`${API_BASE}/api/capabilities`);
  return handleResponse<SystemCapabilities>(res);
}

export async function uploadImage(file: File): Promise<UploadImageResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await apiFetch(`${API_BASE}/api/upload`, {
    method: "POST",
    body: form,
  });
  return handleResponse<UploadImageResponse>(res);
}

export async function previewPreprocess(
  imageId: string,
  removeBackground: boolean
): Promise<{ image_id: string; processed_preview_url: string; warning: string | null }> {
  const res = await apiFetch(
    `${API_BASE}/api/uploads/${imageId}/preview-preprocess?remove_background=${removeBackground}`,
    { method: "POST" }
  );
  return handleResponse(res);
}

export async function startGeneration(payload: GenerateRequest): Promise<GenerateResponse> {
  const res = await apiFetch(`${API_BASE}/api/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse<GenerateResponse>(res);
}

export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  const res = await apiFetch(`${API_BASE}/api/status/${jobId}`);
  return handleResponse<JobStatusResponse>(res);
}

export async function getModelMetadata(modelId: string): Promise<ModelMetadata> {
  const res = await apiFetch(`${API_BASE}/api/models/${modelId}`);
  return handleResponse<ModelMetadata>(res);
}

export async function getModelHistory(): Promise<{ items: HistoryItem[]; total: number }> {
  const res = await apiFetch(`${API_BASE}/api/models/history`);
  return handleResponse<{ items: HistoryItem[]; total: number }>(res);
}

export async function deleteModel(modelId: string): Promise<{ deleted: boolean; model_id: string }> {
  const res = await apiFetch(`${API_BASE}/api/models/${modelId}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export async function getPrivateImageObjectUrl(path: string): Promise<string> {
  const res = await apiFetch(resolveApiUrl(path));
  if (!res.ok) {
    throw new Error(`Could not load image (${res.status})`);
  }
  return URL.createObjectURL(await res.blob());
}

export function getExportUrl(
  modelId: string,
  format: "glb" | "obj" | "stl",
  scaleMm?: number,
): string {
  const base = `${API_BASE}/api/export/${modelId}/${format}`;
  if (format === "stl" && scaleMm && scaleMm > 0) {
    return `${base}?scale_mm=${encodeURIComponent(String(scaleMm))}`;
  }
  return base;
}

export async function downloadModelExport(
  modelId: string,
  format: "glb" | "obj" | "stl",
  scaleMm?: number,
): Promise<void> {
  const response = await apiFetch(
    getExportUrl(modelId, format, scaleMm),
  );
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const error = await response.json();
      message = error.message || error.detail || message;
    } catch {
      // The response may not contain JSON.
    }
    throw new Error(message);
  }

  const blobUrl = URL.createObjectURL(await response.blob());
  const anchor = document.createElement("a");
  anchor.href = blobUrl;
  anchor.download = `${modelId}.${format}`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
}
