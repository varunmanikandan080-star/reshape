import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Box, Download, ExternalLink, Search, Trash2, Plus } from "lucide-react";
import Navbar from "../components/layout/Navbar";
import Footer from "../components/layout/Footer";
import KineticWords from "../components/ui/KineticWords";
import InteractiveTiltCard from "../components/ui/InteractiveTiltCard";
import PageBackdrop from "../components/layout/PageBackdrop";
import {
  deleteModel,
  downloadModelExport,
  getModelHistory,
  getPrivateImageObjectUrl,
} from "../services/api";
import { formatBytes, formatDate, formatNumber } from "../utils/format";
import type { HistoryItem } from "../types/generation";

export default function Creations() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [filterMode, setFilterMode] = useState<"all" | "ai" | "demo">("all");
  const [sortBy, setSortBy] = useState<"newest" | "oldest" | "polygons">("newest");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [imageUrls, setImageUrls] = useState<Record<string, string>>({});
  const [exportError, setExportError] = useState<string | null>(null);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [imageError, setImageError] = useState<string | null>(null);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const res = await getModelHistory();
      setItems(res.items);
      setHistoryError(null);
    } catch (err) {
      setItems([]);
      setHistoryError(err instanceof Error ? err.message : "Could not load your models.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  useEffect(() => {
    let active = true;
    const objectUrls: string[] = [];
    let loadError: string | null = null;

    Promise.all(
      items.map(async (item) => {
        if (!item.original_image_url) return [item.id, null] as const;
        try {
          const url = await getPrivateImageObjectUrl(item.original_image_url);
          objectUrls.push(url);
          return [item.id, url] as const;
        } catch (err) {
          loadError =
            err instanceof Error ? err.message : "Could not load a model preview image.";
          return [item.id, null] as const;
        }
      }),
    )
      .then((entries) => {
        if (active) {
          setImageUrls(
            Object.fromEntries(
              entries.filter((entry): entry is readonly [string, string] => entry[1] !== null),
            ),
          );
          setImageError(loadError);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setImageError(err instanceof Error ? err.message : "Could not load model preview images.");
        }
      });

    return () => {
      active = false;
      objectUrls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [items]);

  const filtered = useMemo(() => {
    return items
      .filter((item) => {
        if (filterMode === "ai" && item.is_demo) return false;
        if (filterMode === "demo" && !item.is_demo) return false;
        if (search.trim() && !item.model_name.toLowerCase().includes(search.trim().toLowerCase())) {
          return false;
        }
        return true;
      })
      .sort((a, b) => {
        if (sortBy === "oldest") return a.created_at.localeCompare(b.created_at);
        if (sortBy === "polygons") return b.polygon_count - a.polygon_count;
        return b.created_at.localeCompare(a.created_at);
      });
  }, [items, filterMode, search, sortBy]);

  const handleDelete = async (id: string) => {
    try {
      await deleteModel(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Could not delete the model.");
    } finally {
      setConfirmDeleteId(null);
    }
  };

  const handleExport = async (id: string) => {
    setExportError(null);
    try {
      await downloadModelExport(id, "glb");
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Export failed.");
    }
  };

  return (
    <div className="relative isolate flex min-h-screen flex-col text-white">
      <PageBackdrop />
      <Navbar />

      <main className="relative z-10 flex-1 pt-24 pb-16 px-4 sm:px-6 lg:px-8 max-w-7xl w-full mx-auto">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <p className="text-xs font-mono uppercase tracking-[0.2em] text-cyan-300 mb-2">
              Cloud Model Library
            </p>
            <h1 className="font-display text-3xl sm:text-4xl font-bold text-white">
              <KineticWords text="My Creations" />
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Browse, re-open, export, or delete previously generated 3D models.
            </p>
          </div>
          {(historyError || imageError || exportError) && (
            <p role="alert" className="mb-4 rounded-lg border border-rose-400/20 bg-rose-400/[0.08] px-3 py-2 text-sm text-rose-200">
              {historyError || imageError || exportError}
            </p>
          )}
          <Link
            to="/studio"
            data-magnetic
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 px-4 py-2.5 text-sm font-medium text-white hover:brightness-110 w-fit"
          >
            <Plus className="h-4 w-4" />
            New 3D Model
          </Link>
        </div>

        {/* Search, Filter, Sort bar */}
        <div className="glass-panel rounded-2xl p-4 mb-8 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search models by name..."
              className="w-full rounded-xl border border-white/10 bg-[#0a0c14] pl-10 pr-4 py-2 text-sm text-white placeholder:text-slate-500 focus:border-violet-400 focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <select
              value={filterMode}
              onChange={(e) => setFilterMode(e.target.value as "all" | "ai" | "demo")}
              className="rounded-xl border border-white/10 bg-[#0a0c14] px-3 py-2 text-xs text-slate-200 focus:border-violet-400 focus:outline-none"
            >
              <option value="all">All Models</option>
              <option value="ai">AI Reconstructed</option>
              <option value="demo">Demo Samples</option>
            </select>

            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as "newest" | "oldest" | "polygons")}
              className="rounded-xl border border-white/10 bg-[#0a0c14] px-3 py-2 text-xs text-slate-200 focus:border-violet-400 focus:outline-none"
            >
              <option value="newest">Newest First</option>
              <option value="oldest">Oldest First</option>
              <option value="polygons">Highest Polygons</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="py-20 text-center text-sm text-slate-400">Loading generation history...</div>
        ) : filtered.length === 0 ? (
          <div className="glass-panel rounded-2xl p-12 text-center space-y-4">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.03] text-slate-400">
              <Box className="h-7 w-7" />
            </div>
            <h3 className="font-display text-lg font-semibold text-white">No models found</h3>
            <p className="text-sm text-slate-400 max-w-md mx-auto">
              {items.length === 0
                ? "You haven't generated any 3D models yet. Head to the 3D Studio to upload an image or try Demo Mode."
                : "No models match your current search or filter."}
            </p>
            <Link
              to="/studio"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 px-5 py-2.5 text-sm font-medium text-white"
            >
              Open 3D Studio
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filtered.map((item) => (
              <InteractiveTiltCard
                key={item.id}
                className="glass-panel rounded-2xl overflow-hidden flex flex-col justify-between hover:border-violet-400/35 transition-all"
              >
                <div>
                  <div className="h-44 bg-gradient-to-b from-[#131625] to-[#0a0c14] relative flex items-center justify-center overflow-hidden border-b border-white/[0.06]">
                    {imageUrls[item.id] ? (
                      <img
                        src={imageUrls[item.id]}
                        alt={item.model_name}
                        className="h-full w-full object-contain p-3"
                      />
                    ) : (
                      <div className="flex flex-col items-center gap-2 text-slate-400">
                        <Box className="h-10 w-10 text-violet-400/80" />
                        <span className="text-[11px] font-mono">3D MESH ASSET</span>
                      </div>
                    )}
                    <span
                      className={`absolute top-3 left-3 rounded-md px-2 py-0.5 text-[10px] font-mono border ${
                        item.is_demo
                          ? "bg-amber-500/15 border-amber-400/30 text-amber-300"
                          : "bg-cyan-500/15 border-cyan-400/30 text-cyan-300"
                      }`}
                    >
                      {item.is_demo ? "DEMO SAMPLE" : "AI GENERATED"}
                    </span>
                  </div>

                  <div className="p-5 space-y-3">
                    <div>
                      <h3 className="font-display text-base font-semibold text-white truncate">
                        {item.model_name}
                      </h3>
                      <p className="text-xs text-slate-400 mt-0.5">{formatDate(item.created_at)}</p>
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-[11px] font-mono">
                      <div className="rounded-lg bg-white/[0.03] px-2.5 py-1.5">
                        <span className="block text-slate-500">POLYS</span>
                        <span className="text-slate-200">{formatNumber(item.polygon_count)}</span>
                      </div>
                      <div className="rounded-lg bg-white/[0.03] px-2.5 py-1.5">
                        <span className="block text-slate-500">SIZE</span>
                        <span className="text-slate-200">{formatBytes(item.file_size)}</span>
                      </div>
                      <div className="rounded-lg bg-white/[0.03] px-2.5 py-1.5">
                        <span className="block text-slate-500">COLOR</span>
                        <span className="text-slate-200">{item.texture_available ? "Yes" : "No"}</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="px-5 pb-5 pt-2 flex items-center justify-between gap-2">
                  <Link
                    to={`/studio?modelId=${item.id}`}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-violet-600/25 border border-violet-400/35 py-2 text-xs font-medium text-white hover:bg-violet-600/40 transition-colors"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Open in Studio
                  </Link>

                  <button
                    type="button"
                    onClick={() => handleExport(item.id)}
                    className="inline-flex items-center justify-center gap-1 rounded-xl border border-white/10 bg-white/[0.03] px-3 py-2 text-xs text-slate-200 hover:border-cyan-400/40 hover:text-white transition-colors"
                    title="Export GLB"
                  >
                    <Download className="h-3.5 w-3.5 text-cyan-300" />
                    GLB
                  </button>

                  <button
                    type="button"
                    onClick={() => setConfirmDeleteId(item.id)}
                    className="inline-flex items-center justify-center rounded-xl border border-white/10 bg-white/[0.03] p-2 text-slate-400 hover:border-rose-500/40 hover:text-rose-300 transition-colors"
                    title="Delete model"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </InteractiveTiltCard>
            ))}
          </div>
        )}
      </main>

      {confirmDeleteId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="glass-panel max-w-sm w-full rounded-2xl p-6 space-y-4">
            <h3 className="font-display text-lg font-semibold text-white">Delete 3D Model?</h3>
            <p className="text-sm text-slate-300">
              This will permanently remove the generated mesh files and metadata from your local workspace.
            </p>
            <div className="flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setConfirmDeleteId(null)}
                className="rounded-lg border border-white/10 px-4 py-2 text-xs font-medium text-slate-300 hover:text-white"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => handleDelete(confirmDeleteId)}
                className="rounded-lg bg-rose-600 px-4 py-2 text-xs font-medium text-white hover:bg-rose-500"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      <Footer />
    </div>
  );
}
