import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, Check, Sparkles } from "lucide-react";
import Navbar from "../components/layout/Navbar";
import Footer from "../components/layout/Footer";
import PageBackdrop from "../components/layout/PageBackdrop";
import { useReducedMotion } from "../hooks/useReducedMotion";

const HIGHLIGHTS = [
  "AI-powered reconstruction",
  "Interactive 3D preview",
  "Multiple export formats",
  "Simple creation workflow",
];

const DESTINATIONS = [
  {
    title: "Product & Features",
    description: "Explore the image-to-3D demo, reconstruction, viewing, and export capabilities.",
    to: "/product",
  },
  {
    title: "Browse the showcase",
    description: "Rotate a collection of clearly labelled 3D sample objects.",
    to: "/showcase",
  },
  {
    title: "Create in the Studio",
    description: "Upload an image, generate a model, inspect it in 3D, and export your result.",
    to: "/studio",
  },
];

export default function Landing() {
  const reducedMotion = useReducedMotion();

  return (
    <div className="relative isolate min-h-screen overflow-x-hidden bg-[#07080d] text-white">
      <Navbar />

      <section className="relative z-10 isolate flex min-h-[100svh] items-center overflow-hidden bg-grid-subtle pt-28 pb-24 sm:pt-36 sm:pb-28">
        <video
          className="pointer-events-none absolute inset-0 z-0 h-full w-full object-cover object-[62%_center]"
          src="/chrono-fractal-home.mp4"
          autoPlay={!reducedMotion}
          loop
          muted
          playsInline
          preload="auto"
          aria-hidden="true"
          tabIndex={-1}
          style={{ filter: "brightness(1.45) saturate(1.08) contrast(1.03)" }}
        />
        <div className="pointer-events-none absolute inset-0 z-[1] bg-gradient-to-r from-[#07080d]/95 via-[#07080d]/65 to-[#07080d]/20" />
        <div className="pointer-events-none absolute inset-0 z-[1] bg-gradient-to-t from-[#07080d]/70 via-transparent to-[#07080d]/25" />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 z-[1]"
          style={{
            background:
              "radial-gradient(ellipse at 66% 48%, rgba(138,234,255,0.12) 0%, rgba(148,97,255,0.1) 23%, transparent 52%)",
            mixBlendMode: "screen",
          }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 bottom-0 z-[2] h-44 bg-gradient-to-b from-transparent via-[#080D19]/20 to-[#080D19]/45"
        />
        <div
          className="pointer-events-none absolute -top-40 left-1/2 z-[2] h-[500px] w-[900px] -translate-x-1/2 rounded-full opacity-25 blur-[120px]"
          style={{ background: "linear-gradient(135deg, #7c3aed 0%, #22d3ee 100%)" }}
        />

        <div className="relative z-10 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-3xl">
            <motion.div
              className="space-y-6"
              initial={reducedMotion ? false : { opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55 }}
            >
              <div className="inline-flex items-center gap-2 rounded-full border border-violet-500/30 bg-violet-500/10 px-3.5 py-1.5 text-[11px] font-mono uppercase tracking-[0.2em] text-violet-200">
                <Sparkles className="h-3.5 w-3.5 text-cyan-300" />
                AI-POWERED 3D GENERATION
              </div>

              <h1 className="font-display text-4xl font-bold leading-[1.05] tracking-tight sm:text-6xl lg:text-[64px]">
                <span className="block">Your Images.</span>
                <span className="mt-1 block bg-gradient-to-r from-violet-400 via-lavender-soft to-cyan-300 bg-clip-text text-transparent">
                  Reimagined in 3D.
                </span>
              </h1>

              <p className="max-w-xl text-base sm:text-lg text-slate-300 leading-relaxed">
                Upload one clear object photo. Transform it into a rotatable 3D model, inspect the
                result, and export it as GLB, OBJ, or STL.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link
                  to="/studio"
                  data-magnetic
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-violet-600/25 hover:brightness-110 transition-all"
                >
                  Start Creating
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to="/how-it-works"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.03] px-6 py-3.5 text-sm font-medium text-slate-200 hover:bg-white/[0.07] hover:border-white/25 transition-all"
                >
                  Explore the Technology
                </Link>
              </div>

              <p className="text-xs font-mono text-slate-400">
                No 3D modelling experience required.
              </p>
              <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-white/10 pt-4 text-[11px] font-mono uppercase tracking-[0.12em] text-slate-300">
                <span><span className="mr-1.5 text-violet-300">01</span>Upload</span>
                <span><span className="mr-1.5 text-violet-300">02</span>Reconstruct</span>
                <span><span className="mr-1.5 text-violet-300">03</span>Explore &amp; export</span>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      <div className="relative z-20 isolate -mt-24 pt-24">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 -top-24 bottom-0 z-0 overflow-hidden"
          style={{
            maskImage: "linear-gradient(to bottom, transparent 0, black 112px)",
            WebkitMaskImage: "linear-gradient(to bottom, transparent 0, black 112px)",
          }}
        >
          <PageBackdrop fixed={false} />
        </div>
        <div className="relative z-10">
          <div className="border-y border-white/[0.08] bg-[#0a0c13]/60 backdrop-blur-sm">
            <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-5">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {HIGHLIGHTS.map((item) => (
                  <div key={item} className="flex items-center gap-2.5 text-xs sm:text-sm text-slate-300">
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-cyan-500/15 text-cyan-300">
                      <Check className="h-3 w-3" />
                    </span>
                    <span>{item}</span>
                  </div>
                ))}
            </div>
          </div>
          </div>

          <section className="py-20 sm:py-28">
            <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
              <div className="mb-10 max-w-2xl">
                <p className="mb-3 text-xs font-mono uppercase tracking-[0.2em] text-violet-300">
                  Discover Transform2Shape
                </p>
                <h2 className="font-display text-3xl font-bold tracking-tight text-white sm:text-4xl">
                  From one image to a finished 3D model.
                </h2>
                <p className="mt-3 text-base leading-relaxed text-slate-300">
                  Choose a photo, let the reconstruction pipeline build the shape, then rotate,
                  review, and download your model.
                </p>
              </div>
              <div className="grid gap-5 md:grid-cols-3">
                {DESTINATIONS.map((destination) => (
                  <Link
                    key={destination.to}
                    to={destination.to}
                    className="group rounded-2xl border border-white/[0.08] bg-[#07080d]/55 p-6 backdrop-blur-sm transition-colors hover:border-violet-400/40 hover:bg-[#07080d]/70"
                  >
                    <h3 className="font-display text-lg font-semibold text-white">{destination.title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-400">{destination.description}</p>
                    <span className="mt-5 inline-flex items-center gap-2 text-sm font-medium text-cyan-300">
                      Explore <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                    </span>
                  </Link>
                ))}
              </div>
            </div>
          </section>

          <section className="relative overflow-hidden border-t border-white/[0.08] py-20 sm:py-28">
            <div
              className="pointer-events-none absolute inset-0 opacity-30"
              style={{
                background:
                  "radial-gradient(ellipse at center, rgba(124,58,237,0.35) 0%, rgba(34,211,238,0.12) 45%, transparent 75%)",
              }}
            />
            <div className="relative mx-auto max-w-4xl space-y-6 px-4 text-center">
              <h2 className="font-display text-4xl font-bold tracking-tight text-white sm:text-6xl">
                Your next dimension starts here.
              </h2>
              <p className="mx-auto max-w-xl text-base text-slate-300 sm:text-lg">
                Upload an image. Let AI build the shape. Explore what&apos;s possible.
              </p>
              <Link
                to="/studio"
                data-magnetic
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 px-8 py-4 text-base font-semibold text-white shadow-xl shadow-violet-600/30 transition-all hover:brightness-110"
              >
                Create Your First 3D Model
                <ArrowRight className="h-5 w-5" />
              </Link>
            </div>
          </section>
        </div>
      </div>

      <Footer />
    </div>
  );
}
