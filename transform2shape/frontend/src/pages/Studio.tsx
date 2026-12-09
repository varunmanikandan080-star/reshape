import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { CheckCircle2, LoaderCircle, WifiOff } from "lucide-react";
import Navbar from "../components/layout/Navbar";
import PageBackdrop from "../components/layout/PageBackdrop";
import UploadPanel from "../components/studio/UploadPanel";
import ModelViewer from "../components/three/ModelViewer";
import GenerationPanel from "../components/studio/GenerationPanel";
import ModelStats from "../components/studio/ModelStats";
import ExportPanel from "../components/studio/ExportPanel";
import ProcessingStatus from "../components/studio/ProcessingStatus";
import ToastContainer, { type ToastMessage } from "../components/ui/Toast";
import {
  getCapabilities,
  getModelMetadata,
  resolveApiUrl,
  startGeneration,
  uploadImage,
} from "../services/api";
import { useJobPolling } from "../hooks/useJobPolling";
import type {
  JobStatus,
  JobStatusResponse,
  ModelMetadata,
  QualityPreset,
  SystemCapabilities,
  UploadImageResponse,
} from "../types/generation";
import { useReducedMotion } from "../hooks/useReducedMotion";

type ModelLoadState = "idle" | "loading" | "ready" | "error";
type ServiceState = "ready" | "checking" | "offline";

function ServiceIndicator({
  label,
  state,
}: {
  label: string;
  state: ServiceState;
}) {
  const StateIcon =
    state === "ready" ? CheckCircle2 : state === "offline" ? WifiOff : LoaderCircle;

  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-slate-300/[0.10] bg-[#080D19]/55 px-3 py-2 text-xs text-slate-100"
      role="status"
      aria-label={`${label}: ${state}`}
    >
      <StateIcon
        className={`h-3.5 w-3.5 shrink-0 ${
          state === "ready"
            ? "text-emerald-300"
            : state === "offline"
            ? "text-amber-300"
            : "text-slate-400 motion-safe:animate-spin"
        }`}
      />
      <span className="whitespace-nowrap">{label}</span>
    </div>
  );
}

export default function Studio() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [capabilities, setCapabilities] = useState<SystemCapabilities | null>(null);
  const [backendState, setBackendState] = useState<ServiceState>("checking");
  const [rendererState, setRendererState] = useState<ServiceState>("checking");
  const [modelLoadState, setModelLoadState] = useState<ModelLoadState>("idle");
  const [uploadedImages, setUploadedImages] = useState<UploadImageResponse[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [qualityPreset, setQualityPreset] = useState<QualityPreset>("standard");
  const [inputMode, setInputMode] = useState<"image" | "text">("image");
  const [textPrompt, setTextPrompt] = useState("");

  const [jobId, setJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [currentStage, setCurrentStage] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [model, setModel] = useState<ModelMetadata | null>(null);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const reducedMotion = useReducedMotion();

  const handleRendererStatus = useCallback((active: boolean) => {
    setRendererState(active ? "ready" : "offline");
  }, []);

  const handleModelLoadState = useCallback((state: ModelLoadState) => {
    setModelLoadState(state);
  }, []);

  const addToast = useCallback((type: ToastMessage["type"], text: string) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev, { id, type, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5000);
  }, []);

  useEffect(() => {
    getCapabilities()
      .then((caps) => {
        setCapabilities(caps);
        setBackendState("ready");
      })
      .catch(() => {
        setBackendState("offline");
        addToast("error", "Could not reach backend API. Ensure FastAPI is running on port 8000.");
      });
  }, [addToast]);

  useEffect(() => {
    const paramModelId = searchParams.get("modelId");
    if (paramModelId) {
      getModelMetadata(paramModelId)
        .then((meta) => {
          setModel(meta);
          setJobStatus("COMPLETED");
          setCurrentStage("Loaded from Creations history");
        })
        .catch((err) => {
          addToast("error", err instanceof Error ? err.message : "Failed to load model");
        });
    }
  }, [searchParams, addToast]);

  const handleFilesSelected = async (files: File[], append = false) => {
    setIsUploading(true);
    setErrorMessage(null);
    try {
      const uploaded: UploadImageResponse[] = [];
      for (const file of files) {
        const res = await uploadImage(file);
        uploaded.push(res);
      }
      setUploadedImages((prev) => (append ? [...prev, ...uploaded] : uploaded));
      if (!append) {
        setModel(null);
        setJobId(null);
        setJobStatus(null);
        setCurrentStage("");
        setSearchParams({}, { replace: true });
      }
      setInputMode("image");
      addToast(
        "success",
        uploaded.length > 1
          ? `Uploaded ${uploaded.length} views for multi-view 3D reconstruction`
          : `Uploaded ${uploaded[0].filename} (${uploaded[0].width}×${uploaded[0].height})`,
      );
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Upload failed";
      addToast("error", msg);
    } finally {
      setIsUploading(false);
    }
  };

  const handleGenerate = async () => {
    setErrorMessage(null);
    setJobStatus("QUEUED");
    setCurrentStage("Submitting job...");
    try {
      const res = await startGeneration(
        inputMode === "text"
          ? {
              text_prompt: textPrompt.trim(),
              remove_background: true,
              quality_preset: qualityPreset,
              demo_mode: false,
            }
          : {
              image_id: uploadedImages[0]?.image_id,
              image_ids: uploadedImages.map((img) => img.image_id),
              remove_background: true,
              quality_preset: qualityPreset,
              demo_mode: false,
            },
      );
      setJobId(res.job_id);
      setJobStatus(res.status);
      setCurrentStage(res.current_stage);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to start generation";
      setJobStatus("FAILED");
      setErrorMessage(msg);
      addToast("error", msg);
    }
  };

  const isPollingActive =
    jobId !== null && jobStatus !== null && jobStatus !== "COMPLETED" && jobStatus !== "FAILED";

  const handleJobUpdate = useCallback(
    (status: JobStatusResponse) => {
      setJobStatus(status.status);
      setCurrentStage(status.current_stage);
      if (status.status === "FAILED") {
        const msg = status.error_message || "Generation failed";
        setErrorMessage(msg);
        addToast("error", msg);
      } else if (status.status === "COMPLETED" && status.model_id) {
        getModelMetadata(status.model_id)
          .then((meta) => {
            setModel(meta);
            setSearchParams({ modelId: meta.id }, { replace: true });
            addToast("success", meta.is_demo ? "Demo sample loaded in 3D Viewport." : "3D model generated!");
          })
          .catch((err) => {
            addToast("error", err instanceof Error ? err.message : "Failed to fetch model metadata");
          });
      }
    },
    [addToast, setSearchParams]
  );

  const handlePollError = useCallback(
    (msg: string) => {
      setJobStatus("FAILED");
      setErrorMessage(msg);
      addToast("error", msg);
    },
    [addToast]
  );

  useJobPolling(jobId, isPollingActive, handleJobUpdate, handlePollError);

  const isGenerating =
    jobStatus === "QUEUED" ||
    jobStatus === "PREPROCESSING" ||
    jobStatus === "GENERATING" ||
    jobStatus === "POSTPROCESSING";

  const canGenerate =
    inputMode === "text"
      ? Boolean(textPrompt.trim().length > 0 && capabilities?.triposr_available)
      : Boolean(uploadedImages.length > 0 && backendState === "ready");

  const aiEngineState: ServiceState =
    backendState !== "ready"
      ? backendState
      : capabilities?.triposr_available || uploadedImages.length > 0
      ? "ready"
      : "offline";
  const aiEngineLabel =
    backendState === "checking"
      ? "AI Engine Checking"
      : backendState === "offline"
      ? "AI Engine Unavailable"
      : capabilities?.blip3d_available
      ? "BLIP-3D Ready"
      : capabilities?.triposr_available
      ? "AI Engine Ready"
      : uploadedImages.length > 0
      ? "Image Fallback Ready"
      : "AI Engine Unavailable";

  return (
    <div className="relative isolate min-h-screen bg-[#080D19] text-white flex flex-col">
      <PageBackdrop />
      <div aria-hidden="true" className="fixed inset-0 z-[1] pointer-events-none bg-[#080D19]/55" />
      <Navbar />

      <main className="relative z-10 mx-auto flex w-full max-w-[1680px] flex-1 flex-col gap-5 px-4 pb-8 pt-24 sm:px-6 lg:px-8">
        <header className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
          <div className="min-w-0">
            <p className="mb-2 flex items-center gap-2 text-xs font-mono font-medium uppercase tracking-[0.2em] text-violet-200">
              Creation System
              <span className="h-px w-8 bg-gradient-to-r from-violet-300/70 to-transparent" />
            </p>
            <h1 className="font-display text-3xl font-semibold tracking-tight text-[#F4F5FA] sm:text-4xl">
              3D Creation <span className="text-[#B69AFF]">Studio</span>
            </h1>
            <p className="mt-2 max-w-xl text-base text-[#A4AEC2]">
              Upload an image. Initiate reconstruction. Explore another dimension.
            </p>
          </div>

          <div className="flex flex-wrap gap-2 lg:justify-end">
            <ServiceIndicator
              label={backendState === "ready" ? "System Online" : backendState === "offline" ? "System Offline" : "Connecting"}
              state={backendState}
            />
            <ServiceIndicator label={aiEngineLabel} state={aiEngineState} />
            <ServiceIndicator
              label={
                rendererState === "ready"
                  ? "3D Renderer Active"
                  : rendererState === "offline"
                  ? "3D Renderer Unavailable"
                  : "3D Renderer Starting"
              }
              state={rendererState}
            />
          </div>
        </header>

        <div className="grid grid-cols-1 items-stretch gap-4 lg:grid-cols-12 xl:gap-5">
          <motion.div
            className="lg:col-span-3"
            initial={reducedMotion ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, ease: "easeOut" }}
          >
            <UploadPanel
              uploadedImages={uploadedImages}
              isUploading={isUploading}
              onFilesSelected={handleFilesSelected}
              onRemoveImageAt={(id) =>
                setUploadedImages((prev) => prev.filter((img) => img.image_id !== id))
              }
              onClearAll={() => setUploadedImages([])}
              onValidationError={(msg) => addToast("error", msg)}
            />
          </motion.div>

          <motion.div
            className="lg:col-span-6"
            initial={reducedMotion ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, delay: reducedMotion ? 0 : 0.06, ease: "easeOut" }}
          >
            <ModelViewer
              modelUrl={model ? resolveApiUrl(model.preview_url) : null}
              hasTextures={Boolean(model?.texture_available)}
              isDemo={Boolean(model?.is_demo)}
              isGenerating={isGenerating}
              currentStage={currentStage}
              onRendererStatus={handleRendererStatus}
              onModelLoadState={handleModelLoadState}
            />
          </motion.div>

          <motion.div
            className="lg:col-span-3"
            initial={reducedMotion ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, delay: reducedMotion ? 0 : 0.12, ease: "easeOut" }}
          >
            <GenerationPanel
              capabilities={capabilities}
              qualityPreset={qualityPreset}
              onChangeQuality={setQualityPreset}
              inputMode={inputMode}
              onChangeInputMode={setInputMode}
              textPrompt={textPrompt}
              onChangeTextPrompt={setTextPrompt}
              imageCount={uploadedImages.length}
              canGenerate={canGenerate}
              isGenerating={isGenerating}
              errorMessage={errorMessage}
              onGenerate={handleGenerate}
            />
          </motion.div>
        </div>

        <div className="grid grid-cols-1 items-stretch gap-4 lg:grid-cols-12 xl:gap-5">
          <div className="lg:col-span-3">
            <ProcessingStatus
              jobStatus={jobStatus}
              currentStage={currentStage}
              hasUploadedImage={uploadedImages.length > 0 || (inputMode === "text" && textPrompt.trim().length > 0)}
              demoMode={false}
              modelLoadState={modelLoadState}
            />
          </div>
          <div className="lg:col-span-6">
            <ModelStats model={model} />
          </div>
          <div className="lg:col-span-3">
            <ExportPanel
              modelId={model?.id || null}
              supportedFormats={capabilities?.supported_export_formats ?? null}
            />
          </div>
        </div>
      </main>

      <ToastContainer
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
