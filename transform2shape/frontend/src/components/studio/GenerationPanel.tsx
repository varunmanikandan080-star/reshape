import { AlertCircle, Cpu, Image as ImageIcon, RotateCw, Sparkles, Type } from "lucide-react";
import type { QualityPreset, SystemCapabilities } from "../../types/generation";

interface GenerationPanelProps {
  capabilities: SystemCapabilities | null;
  qualityPreset: QualityPreset;
  onChangeQuality: (q: QualityPreset) => void;
  inputMode: "image" | "text";
  onChangeInputMode: (mode: "image" | "text") => void;
  textPrompt: string;
  onChangeTextPrompt: (prompt: string) => void;
  imageCount: number;
  canGenerate: boolean;
  isGenerating: boolean;
  errorMessage: string | null;
  onGenerate: () => void;
}

export default function GenerationPanel({
  capabilities,
  qualityPreset,
  onChangeQuality,
  inputMode,
  onChangeInputMode,
  textPrompt,
  onChangeTextPrompt,
  imageCount,
  canGenerate,
  isGenerating,
  errorMessage,
  onGenerate,
}: GenerationPanelProps) {
  return (
    <section className="studio-panel rounded-xl p-4 sm:p-5 flex flex-col gap-4 h-full" aria-labelledby="reconstruction-title">
      <div className="flex items-center gap-2.5">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-violet-500/15 text-xs font-mono font-medium text-violet-200 ring-1 ring-violet-300/25">
          02
        </span>
        <h2 id="reconstruction-title" className="font-display text-base font-semibold text-slate-100">
          Reconstruction Parameters
        </h2>
      </div>

      {/* Hardware & AI Status */}
      {capabilities && (
        <div
          className={`rounded-xl border p-3 text-sm space-y-1 ${
            capabilities.triposr_available
              ? "border-cyan-300/20 bg-cyan-300/[0.04] text-slate-200"
              : "border-amber-300/20 bg-amber-300/[0.04] text-amber-100"
          }`}
        >
          <div className="flex items-center gap-1.5 font-medium">
            <Cpu className="h-3.5 w-3.5 shrink-0 text-cyan-200" />
            <span>
              Compute: {capabilities.device_active.toUpperCase()}
              {capabilities.gpu_name ? ` (${capabilities.gpu_name})` : ""}
            </span>
          </div>
          <p className="text-xs opacity-90 leading-relaxed" title={capabilities.triposr_status_message}>
            {capabilities.triposr_available
              ? capabilities.triposr_status_message
              : imageCount > 0
              ? "TripoSR weights are unavailable. Uploaded images will use an image-derived relief instead of unrelated demo geometry."
              : "TripoSR is not available on this system."}
          </p>
        </div>
      )}

      {/* Quality Preset (mapped honestly to TripoSR marching-cubes resolution) */}
      <div className="space-y-2">
        <label className="block text-sm font-medium text-slate-200">
          Reconstruction Resolution
        </label>
        <div className="grid grid-cols-3 gap-2">
          {(
            [
              { id: "draft", label: "Draft", sub: "128³" },
              { id: "standard", label: "Standard", sub: "256³" },
              { id: "high", label: "High", sub: "320³" },
            ] as const
          ).map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => onChangeQuality(p.id)}
              aria-pressed={qualityPreset === p.id}
              className={`rounded-xl border py-2.5 px-2 text-center transition-all ${
                qualityPreset === p.id
                  ? "border-violet-300/50 bg-violet-400/[0.11] text-white shadow-[0_0_18px_rgba(148,97,255,0.12)]"
                  : "border-slate-300/[0.10] bg-[#080D19]/45 text-slate-400 hover:border-violet-300/30 hover:text-slate-100"
              }`}
            >
              <span className="block text-sm font-medium">{p.label}</span>
              <span className="block text-xs font-mono text-slate-400">{p.sub}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Texture note */}
      <div className="rounded-xl border border-slate-300/[0.08] bg-[#080D19]/40 p-3 text-xs text-slate-300 leading-relaxed">
        <span className="font-medium text-slate-200">Materials & Color: </span>
        TripoSR outputs vertex-colored geometry. GLB preserves these colors; STL is geometry-only.
      </div>

      {/* Input Mode: Image(s) vs Text-to-3D */}
      <div className="rounded-xl border border-slate-300/[0.08] bg-[#080D19]/40 p-3.5 space-y-3">
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={() => onChangeInputMode("image")}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg border py-2 px-2.5 text-xs font-medium transition-all ${
              inputMode === "image"
                ? "border-violet-300/50 bg-violet-400/15 text-white"
                : "border-white/10 bg-white/[0.02] text-slate-400 hover:text-white"
            }`}
          >
            <ImageIcon className="h-3.5 w-3.5" />
            {imageCount > 1 ? `Multi-View (${imageCount})` : "            Image Inputs"}
          </button>
          <button
            type="button"
            onClick={() => onChangeInputMode("text")}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg border py-2 px-2.5 text-xs font-medium transition-all ${
              inputMode === "text"
                ? "border-cyan-300/50 bg-cyan-400/15 text-white"
                : "border-white/10 bg-white/[0.02] text-slate-400 hover:text-white"
            }`}
          >
            <Type className="h-3.5 w-3.5" />
            Text-to-3D
          </button>
        </div>

        {inputMode === "text" && (
          <div className="space-y-2">
            <textarea
              rows={2}
              value={textPrompt}
              onChange={(e) => onChangeTextPrompt(e.target.value)}
              placeholder="Describe an object (e.g., minimalist ceramic coffee mug with curved handle)"
              className="w-full rounded-lg border border-white/15 bg-[#0b0d15] px-3 py-2 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
            />
            {capabilities && capabilities.text_to_3d_available === false && (
              <p className="text-[11px] text-amber-200/90 leading-snug">
                {capabilities.text_to_3d_status_message}
              </p>
            )}
          </div>
        )}
      </div>

      {/* Generate CTA */}
      <button
        type="button"
        data-magnetic
        onClick={onGenerate}
        disabled={!canGenerate || isGenerating}
        className={`mt-1 w-full inline-flex items-center justify-center gap-2 rounded-xl py-3 px-4 text-base font-semibold text-white transition-all ${
          !canGenerate || isGenerating
            ? "bg-slate-800 text-slate-400 cursor-not-allowed"
            : "border border-violet-300/25 bg-gradient-to-r from-[#7650E8] to-[#8B55D7] shadow-[0_8px_24px_rgba(100,67,190,0.24)] hover:brightness-110"
        }`}
      >
        {isGenerating ? (
          <>
            <RotateCw className="h-4 w-4 animate-spin" />
            Generating...
          </>
        ) : (
          <>
            <Sparkles className="h-4 w-4" />
            {inputMode === "text" ? "Generate 3D from Text" : imageCount > 1 ? `Generate 3D Model (${imageCount} images)` : "Generate 3D Model"}
          </>
        )}
      </button>

      {errorMessage && (
        <div className="rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-sm text-rose-200 space-y-2">
          <div className="flex items-start gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-400" />
            <span className="leading-relaxed">{errorMessage}</span>
          </div>
          <button
            type="button"
            onClick={onGenerate}
            disabled={!canGenerate || isGenerating}
            className="rounded-lg border border-rose-400/30 bg-rose-500/15 px-3 py-1 text-xs font-medium text-rose-200 hover:bg-rose-500/25"
          >
            Retry
          </button>
        </div>
      )}
    </section>
  );
}
