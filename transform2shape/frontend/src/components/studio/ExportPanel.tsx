import { useState } from "react";
import { Download } from "lucide-react";
import { downloadModelExport } from "../../services/api";

interface ExportPanelProps {
  modelId: string | null;
  supportedFormats: string[] | null;
}

const FORMATS: { id: "glb" | "obj" | "stl"; label: string; note: string }[] = [
  { id: "glb", label: "GLB", note: "Preferred · Preserves color" },
  { id: "obj", label: "OBJ", note: "Standard mesh" },
  { id: "stl", label: "STL", note: "Z-up · Print scale (mm)" },
];

export default function ExportPanel({ modelId, supportedFormats }: ExportPanelProps) {
  const [scaleMm, setScaleMm] = useState<number>(100);
  const [exportingFormat, setExportingFormat] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async (format: "glb" | "obj" | "stl") => {
    if (!modelId) return;
    setError(null);
    setExportingFormat(format);
    try {
      await downloadModelExport(modelId, format, format === "stl" ? scaleMm : undefined);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setExportingFormat(null);
    }
  };

  return (
    <section className="studio-panel rounded-xl p-4 sm:p-5 space-y-3 h-full" aria-labelledby="model-extraction-title">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-violet-500/15 text-xs font-mono font-medium text-violet-200 ring-1 ring-violet-300/25">
            03
          </span>
          <h2 id="model-extraction-title" className="font-display text-base font-semibold text-slate-100">
            Model Extraction
          </h2>
        </div>

        <label className="flex items-center gap-1.5 text-[11px] font-mono text-slate-300">
          <span>STL Size (mm)</span>
          <input
            type="number"
            min={1}
            max={5000}
            step={5}
            value={scaleMm}
            onChange={(e) => {
              const parsed = Number(e.target.value);
              if (Number.isFinite(parsed)) {
                setScaleMm(Math.min(5000, Math.max(1, parsed)));
              }
            }}
            className="w-16 rounded-md border border-slate-300/15 bg-[#080D19]/70 px-2 py-1 text-right text-xs font-mono text-white focus:border-violet-400/50 focus:outline-none"
          />
        </label>
      </div>

      <div className="grid grid-cols-3 gap-2">
        {FORMATS.map((fmt) => {
          const isSupported =
            supportedFormats?.some((format) => format.toLowerCase() === fmt.id) ?? null;
          const disabled = !modelId || isSupported !== true;
          return (
            <button
              key={fmt.id}
              type="button"
              disabled={disabled || exportingFormat !== null}
              title={
                !modelId
                  ? "Generate a model before exporting"
                  : isSupported === null
                  ? "Backend export capabilities are unavailable"
                  : !isSupported
                  ? `${fmt.label} export is not supported by this backend`
                  : undefined
              }
              onClick={() => handleExport(fmt.id)}
              className={`flex min-w-0 items-center justify-between gap-1.5 rounded-lg border px-2 py-2.5 transition-all ${
                disabled
                  ? "border-slate-300/[0.07] bg-[#080D19]/35 text-slate-500 cursor-not-allowed"
                  : "border-slate-300/[0.12] bg-[#080D19]/45 text-white hover:border-violet-300/40 hover:bg-violet-400/[0.06]"
              }`}
            >
              <div>
                <span className="block text-sm font-semibold font-mono">{fmt.label}</span>
                <span className="block text-[11px] leading-tight text-slate-300">
                  {isSupported === false ? "Not supported" : fmt.note}
                </span>
              </div>
              <Download className={`h-4 w-4 shrink-0 ${disabled ? "text-slate-600" : "text-violet-200"}`} />
            </button>
          );
        })}
      </div>
      {error && <p role="alert" className="text-xs text-rose-200">{error}</p>}
    </section>
  );
}
