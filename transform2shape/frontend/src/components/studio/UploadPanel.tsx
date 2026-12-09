import { useRef, useState } from "react";
import { AlertTriangle, Image as ImageIcon, Plus, RefreshCw, Trash2, UploadCloud, Eye, X } from "lucide-react";
import type { UploadImageResponse } from "../../types/generation";
import { formatBytes } from "../../utils/format";
import { validateClientImageFile } from "../../utils/imageValidation";
import { previewPreprocess, resolveApiUrl } from "../../services/api";

interface UploadPanelProps {
  uploadedImages: UploadImageResponse[];
  isUploading: boolean;
  onFilesSelected: (files: File[], append?: boolean) => void;
  onRemoveImageAt: (imageId: string) => void;
  onClearAll: () => void;
  onValidationError: (msg: string) => void;
}

export default function UploadPanel({
  uploadedImages,
  isUploading,
  onFilesSelected,
  onRemoveImageAt,
  onClearAll,
  onValidationError,
}: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const addMoreRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [processedPreviewUrl, setProcessedPreviewUrl] = useState<string | null>(null);
  const [showingProcessed, setShowingProcessed] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [preprocessWarning, setPreprocessWarning] = useState<string | null>(null);

  const uploadedImage = uploadedImages[0] ?? null;

  const handleFiles = (files: FileList | null, append = false) => {
    if (!files || files.length === 0) return;
    const validFiles: File[] = [];
    for (const file of Array.from(files)) {
      const err = validateClientImageFile(file);
      if (err) {
        onValidationError(err);
        return;
      }
      validFiles.push(file);
    }
    if (!append) {
      setProcessedPreviewUrl(null);
      setShowingProcessed(false);
      setPreprocessWarning(null);
    }
    onFilesSelected(validFiles, append);
  };

  const handleGeneratePreprocessPreview = async () => {
    if (!uploadedImage) return;
    setPreviewLoading(true);
    setPreprocessWarning(null);
    try {
      const res = await previewPreprocess(uploadedImage.image_id, true);
      setProcessedPreviewUrl(resolveApiUrl(res.processed_preview_url));
      setShowingProcessed(true);
      if (res.warning) setPreprocessWarning(res.warning);
    } catch (err) {
      onValidationError(err instanceof Error ? err.message : "Preview failed");
    } finally {
      setPreviewLoading(false);
    }
  };

  const activeImgSrc =
    showingProcessed && processedPreviewUrl
      ? processedPreviewUrl
      : uploadedImage
      ? resolveApiUrl(uploadedImage.preview_url)
      : "";

  return (
    <section className="studio-panel rounded-xl p-4 sm:p-5 flex flex-col gap-4 lg:h-[480px] xl:h-[600px]" aria-labelledby="image-acquisition-title">
      <div className="flex items-center gap-2.5">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-violet-500/15 text-xs font-mono font-medium text-violet-200 ring-1 ring-violet-300/25">
          01
        </span>
        <h2 id="image-acquisition-title" className="font-display text-base font-semibold text-slate-100">
          Image Acquisition
        </h2>
        {uploadedImage && (
          <div className="ml-auto flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => addMoreRef.current?.click()}
              aria-label="Add additional view"
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-mono text-cyan-200 hover:bg-cyan-400/10 transition-colors"
              title="Add multi-view angle"
            >
              <Plus className="h-3.5 w-3.5" />
              Add View
            </button>
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              aria-label="Replace uploaded image"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-violet-400/10 hover:text-violet-100 transition-colors"
              title="Replace image(s)"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => {
                setProcessedPreviewUrl(null);
                setShowingProcessed(false);
                onClearAll();
              }}
              aria-label="Remove uploaded images"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-500/15 hover:text-rose-300 transition-colors"
              title="Remove all"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
        )}
      </div>

      <input
        ref={inputRef}
        type="file"
        multiple
        accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={(e) => handleFiles(e.target.files, false)}
      />
      <input
        ref={addMoreRef}
        type="file"
        multiple
        accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={(e) => handleFiles(e.target.files, true)}
      />

      {!uploadedImage ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          role="button"
          tabIndex={0}
          aria-label="Choose an object image to upload"
          aria-busy={isUploading}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              inputRef.current?.click();
            }
          }}
          onClick={() => inputRef.current?.click()}
          className={`min-h-[250px] sm:min-h-[280px] lg:flex-1 cursor-pointer rounded-xl border border-dashed p-5 flex flex-col items-center justify-center text-center transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-violet-300/70 ${
            dragging
              ? "border-cyan-300/70 bg-cyan-300/[0.07]"
              : "border-violet-300/25 bg-[#080D19]/45 hover:border-violet-300/55 hover:bg-violet-400/[0.04]"
          }`}
        >
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-violet-400/10 border border-violet-300/20 text-violet-200">
            <UploadCloud className="h-6 w-6" strokeWidth={1.7} />
          </div>
          <p className="text-base font-medium text-white">
            {isUploading ? "Validating & uploading..." : "Drag & drop 1 or more object photos"}
          </p>
          <p className="mt-1 text-sm text-slate-400">or click to browse multiple images</p>
          <p className="mt-3 text-xs font-mono text-slate-400">JPG, JPEG, PNG, WEBP · Max 10 MB</p>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="relative aspect-square w-full overflow-hidden rounded-xl border border-white/10 bg-[#08090f]">
            <img
              src={activeImgSrc}
              alt={uploadedImage.filename}
              className="h-full w-full object-contain"
            />
            <span className="absolute top-2.5 left-2.5 rounded-md bg-black/70 px-2 py-0.5 text-xs font-mono text-slate-200 border border-white/10">
              {showingProcessed ? "PROCESSED PREVIEW" : "ORIGINAL"}
            </span>
          </div>

          {/* Before / After toggle */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowingProcessed(false)}
              className={`flex-1 rounded-lg py-2 text-sm font-medium border transition-colors ${
                !showingProcessed
                  ? "border-violet-500/50 bg-violet-500/15 text-white"
                  : "border-white/10 bg-white/[0.02] text-slate-400 hover:text-white"
              }`}
            >
              Original
            </button>
            <button
              type="button"
              onClick={() => {
                if (processedPreviewUrl) {
                  setShowingProcessed(true);
                } else {
                  handleGeneratePreprocessPreview();
                }
              }}
              disabled={previewLoading}
              className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg py-2 text-sm font-medium border transition-colors ${
                showingProcessed
                  ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-200"
                  : "border-white/10 bg-white/[0.02] text-slate-400 hover:text-white"
              }`}
            >
              <Eye className="h-3 w-3" />
              {previewLoading ? "Processing..." : processedPreviewUrl ? "Processed" : "Preview Prep"}
            </button>
          </div>

          {/* Multi-view strip */}
          {uploadedImages.length > 1 && (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-[11px] font-mono text-cyan-200">
                <span>IMAGE INPUTS ({uploadedImages.length})</span>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-400">
                TripoSR uses only the first photo as its 3D reference; extra photos are not fused. Put your clearest front view first.
              </p>
              <div className="flex gap-2 overflow-x-auto pb-1">
                {uploadedImages.map((img, idx) => (
                  <div
                    key={img.image_id}
                    className="relative h-12 w-12 shrink-0 overflow-hidden rounded-lg border border-white/15 bg-[#08090f]"
                  >
                    <img
                      src={resolveApiUrl(img.preview_url)}
                      alt={`View ${idx + 1}`}
                      className="h-full w-full object-cover"
                    />
                    <button
                      type="button"
                      onClick={() => onRemoveImageAt(img.image_id)}
                      aria-label={`Remove view ${idx + 1}`}
                      className="absolute top-0.5 right-0.5 rounded bg-black/75 p-0.5 text-slate-300 hover:text-rose-300"
                    >
                      <X className="h-2.5 w-2.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* File metadata */}
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3 text-sm space-y-1.5">
            <div className="flex items-center justify-between text-slate-300">
              <span className="truncate max-w-[160px] font-medium flex items-center gap-1.5">
                <ImageIcon className="h-3.5 w-3.5 text-violet-300 shrink-0" />
                {uploadedImage.filename}
              </span>
              <span className="font-mono text-slate-400">{formatBytes(uploadedImage.file_size)}</span>
            </div>
            <div className="flex items-center justify-between text-slate-400 font-mono text-xs">
              <span>Dimensions</span>
              <span>
                {uploadedImage.width} × {uploadedImage.height} px
              </span>
            </div>
          </div>

          {preprocessWarning && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-200 flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{preprocessWarning}</span>
            </div>
          )}

          {uploadedImage.warnings.length > 0 && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 space-y-1.5">
              <div className="flex items-center gap-1.5 text-sm font-medium text-amber-300">
                <AlertTriangle className="h-3.5 w-3.5" />
                Image Quality Warnings
              </div>
              <ul className="space-y-1 text-xs text-amber-200/90 list-disc pl-4">
                {uploadedImage.warnings.map((w, idx) => (
                  <li key={idx}>{w}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

    </section>
  );
}
