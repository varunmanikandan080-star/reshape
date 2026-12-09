import { AlertTriangle, CheckCircle2 } from "lucide-react";
import type { ModelMetadata } from "../../types/generation";
import { formatBytes, formatNumber } from "../../utils/format";

interface ModelStatsProps {
  model: ModelMetadata | null;
}

export default function ModelStats({ model }: ModelStatsProps) {
  if (!model) {
    return (
      <section className="studio-panel rounded-xl p-4 sm:p-5" aria-labelledby="model-diagnostics-title">
        <div className="flex items-center justify-between gap-3">
          <h2 id="model-diagnostics-title" className="font-display text-base font-semibold text-white">
            Model Diagnostics
          </h2>
          <span className="font-mono text-xs uppercase tracking-[0.12em] text-slate-400">
            Trimesh Inspector
          </span>
        </div>
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-5">
          {["Vertices", "Faces", "Dimensions", "File Size", "Texture"].map((label) => (
            <div key={label} className="rounded-lg border border-slate-300/[0.07] bg-[#080D19]/35 p-2.5">
              <span className="block text-[11px] font-mono uppercase tracking-[0.1em] text-slate-400">{label}</span>
              <span className="mt-1 block font-mono text-sm text-slate-400">—</span>
            </div>
          ))}
        </div>
        <p className="mt-3 text-xs text-slate-300">
          Validated model statistics will appear here after reconstruction.
        </p>
      </section>
    );
  }

  const warnings = model.validation_details?.warnings || [];

  return (
    <section className="studio-panel rounded-xl p-4 sm:p-5 space-y-3" aria-labelledby="model-diagnostics-title">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div>
            <h2 id="model-diagnostics-title" className="font-display text-base font-semibold text-white">
              Model Diagnostics
            </h2>
            <p className="mt-0.5 text-xs text-slate-300">{model.model_name}</p>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Mesh integrity checks only; this is not a reconstruction-accuracy score.
            </p>
          </div>
          {model.is_demo && (
            <span className="rounded bg-amber-500/15 border border-amber-400/30 px-2 py-0.5 text-xs font-mono text-amber-300">
              DEMO SAMPLE
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 text-xs">
          {warnings.length === 0 ? (
            <span className="inline-flex items-center gap-1 text-emerald-400 font-mono">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {model.validation_status}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 text-amber-300 font-mono">
              <AlertTriangle className="h-3.5 w-3.5" />
              {model.validation_status}
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-sm">
        <div className="rounded-lg bg-[#080D19]/40 border border-slate-300/[0.07] p-2.5">
          <span className="block text-[11px] font-mono uppercase tracking-[0.1em] text-slate-300">Vertices</span>
          <span className="font-mono text-base font-semibold text-white">
            {formatNumber(model.vertex_count)}
          </span>
        </div>

        <div className="rounded-lg bg-[#080D19]/40 border border-slate-300/[0.07] p-2.5">
          <span className="block text-[11px] font-mono uppercase tracking-[0.1em] text-slate-300">Faces</span>
          <span className="font-mono text-base font-semibold text-white">
            {formatNumber(model.polygon_count)}
          </span>
        </div>

        <div className="rounded-lg bg-[#080D19]/40 border border-slate-300/[0.07] p-2.5">
          <span className="block text-[11px] font-mono uppercase tracking-[0.1em] text-slate-300">File Size</span>
          <span className="font-mono text-base font-semibold text-white">
            {formatBytes(model.file_size)}
          </span>
        </div>

        <div className="rounded-lg bg-[#080D19]/40 border border-slate-300/[0.07] p-2.5">
          <span className="block text-[11px] font-mono uppercase tracking-[0.1em] text-slate-300">Texture</span>
          <span className={`font-mono text-base font-semibold ${model.texture_available ? "text-cyan-300" : "text-slate-300"}`}>
            {model.texture_available ? "Available" : "Untextured"}
          </span>
        </div>

        <div className="rounded-lg bg-[#080D19]/40 border border-slate-300/[0.07] p-2.5 col-span-2 sm:col-span-1">
          <span className="block text-[11px] font-mono uppercase tracking-[0.1em] text-slate-300">Dimensions</span>
          <span className="font-mono text-sm font-semibold text-white">
            {model.normalized_dimensions.x} × {model.normalized_dimensions.y} × {model.normalized_dimensions.z} {model.normalized_dimensions.unit_label}
          </span>
        </div>
      </div>

      {warnings.length > 0 && (
        <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 px-3 py-2 text-xs text-amber-100">
          {warnings.join(" ")}
        </div>
      )}
    </section>
  );
}
