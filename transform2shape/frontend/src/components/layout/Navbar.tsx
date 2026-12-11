import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, X, Sparkles } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { getSupabaseClient } from "../../services/supabase";

export function BrandLogo() {
  return (
    <Link to="/home" className="flex items-center gap-2.5 group focus:outline-none">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-white/[0.04] border border-white/10 group-hover:border-violet-400/50 transition-colors">
        <svg viewBox="0 0 40 40" className="h-6 w-6" fill="none" aria-hidden="true">
          <defs>
            <linearGradient id="navLogoGrad" x1="4" y1="4" x2="36" y2="36" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#8b5cf6" />
              <stop offset="100%" stopColor="#22d3ee" />
            </linearGradient>
          </defs>
          <rect
            x="4"
            y="9"
            width="15"
            height="15"
            rx="2.5"
            stroke="url(#navLogoGrad)"
            strokeWidth="2"
            strokeDasharray="3 2"
          />
          <path
            d="M24 7L35 13.5V26.5L24 33L13 26.5V13.5L24 7Z"
            stroke="url(#navLogoGrad)"
            strokeWidth="2"
            fill="rgba(124,58,237,0.18)"
          />
          <path d="M24 7V20M24 20L35 13.5M24 20L13 13.5" stroke="#22d3ee" strokeWidth="1.6" />
        </svg>
      </div>
      <span className="font-display text-lg font-semibold tracking-tight text-white">
        Transform<span className="bg-gradient-to-r from-violet-400 to-cyan-300 bg-clip-text text-transparent">2Shape</span>
      </span>
    </Link>
  );
}

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    const { error } = await getSupabaseClient().auth.signOut();
    if (error) {
      window.alert(`Could not sign out: ${error.message}`);
      return;
    }
    setMobileOpen(false);
    navigate("/login", { replace: true });
  };

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname, location.hash]);

  return (
    <>
      <header
        className={`fixed top-0 inset-x-0 z-50 transition-all duration-300 ${
          scrolled
            ? "bg-[#07080d]/80 backdrop-blur-xl border-b border-white/[0.08] shadow-lg shadow-black/20"
            : "bg-transparent border-b border-transparent"
        }`}
      >
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <BrandLogo />

          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-300">
            <Link
              to="/home"
              aria-current={location.pathname === "/home" ? "page" : undefined}
              className={`relative hover:text-white transition-colors ${location.pathname === "/home" ? "text-white" : ""}`}
            >
              Home
              {location.pathname === "/home" && <motion.span layoutId="active-nav" className="absolute -bottom-[22px] left-0 right-0 h-0.5 rounded-full bg-gradient-to-r from-violet-400 to-cyan-300" />}
            </Link>
            <Link
              to="/product"
              aria-current={location.pathname === "/product" || location.pathname === "/features" ? "page" : undefined}
              className={`relative hover:text-white transition-colors ${location.pathname === "/product" || location.pathname === "/features" ? "text-white" : ""}`}
            >
              Product & Features
              {(location.pathname === "/product" || location.pathname === "/features") && <motion.span layoutId="active-nav" className="absolute -bottom-[22px] left-0 right-0 h-0.5 rounded-full bg-gradient-to-r from-violet-400 to-cyan-300" />}
            </Link>
            <Link
              to="/how-it-works"
              aria-current={location.pathname === "/how-it-works" ? "page" : undefined}
              className={`relative hover:text-white transition-colors ${
                location.pathname === "/how-it-works" ? "text-white" : ""
              }`}
            >
              How It Works
              {location.pathname === "/how-it-works" && <motion.span layoutId="active-nav" className="absolute -bottom-[22px] left-0 right-0 h-0.5 rounded-full bg-gradient-to-r from-violet-400 to-cyan-300" />}
            </Link>
            <Link
              to="/showcase"
              aria-current={location.pathname === "/showcase" ? "page" : undefined}
              className={`relative hover:text-white transition-colors ${location.pathname === "/showcase" ? "text-white" : ""}`}
            >
              Showcase
              {location.pathname === "/showcase" && <motion.span layoutId="active-nav" className="absolute -bottom-[22px] left-0 right-0 h-0.5 rounded-full bg-gradient-to-r from-violet-400 to-cyan-300" />}
            </Link>
            <Link
              to="/creations"
              aria-current={location.pathname === "/creations" ? "page" : undefined}
              className={`relative hover:text-white transition-colors ${
                location.pathname === "/creations" ? "text-white" : ""
              }`}
            >
              My Creations
              {location.pathname === "/creations" && <motion.span layoutId="active-nav" className="absolute -bottom-[22px] left-0 right-0 h-0.5 rounded-full bg-gradient-to-r from-violet-400 to-cyan-300" />}
            </Link>
          </nav>

          <div className="hidden md:flex items-center gap-3">
            <button
              type="button"
              onClick={handleLogout}
              className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-300 hover:text-white hover:bg-white/[0.05] transition-colors"
            >
              Logout
            </button>
            <Link
              to="/studio"
              data-magnetic
              className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-violet-600 to-cyan-500 px-4 py-2 text-sm font-medium text-white shadow-md shadow-violet-600/25 hover:brightness-110 transition-all"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Get Started
            </Link>
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="md:hidden rounded-lg p-2 text-slate-300 hover:bg-white/[0.06] hover:text-white"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        <AnimatePresence initial={false}>
        {mobileOpen && (
          <motion.div
            key="mobile-navigation"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.22, ease: "easeOut" }}
            className="md:hidden overflow-hidden border-t border-white/[0.08] bg-[#07080d]/95 px-4 py-4 backdrop-blur-xl"
          >
          <div className="space-y-3">
            <Link to="/home" className="block py-2 text-sm text-slate-300 hover:text-white">
              Home
            </Link>
            <Link to="/product" className="block py-2 text-sm text-slate-300 hover:text-white">
              Product & Features
            </Link>
            <Link to="/how-it-works" className="block py-2 text-sm text-slate-300 hover:text-white">
              How It Works
            </Link>
            <Link to="/showcase" className="block py-2 text-sm text-slate-300 hover:text-white">
              Showcase
            </Link>
            <Link to="/creations" className="block py-2 text-sm text-slate-300 hover:text-white">
              My Creations
            </Link>
            <div className="pt-3 border-t border-white/[0.08] flex items-center gap-3">
              <button
                type="button"
                onClick={handleLogout}
                className="flex-1 rounded-lg border border-white/10 py-2 text-sm text-slate-300 hover:text-white"
              >
                Logout
              </button>
              <Link
                to="/studio"
                data-magnetic
                className="flex-1 text-center rounded-lg bg-gradient-to-r from-violet-600 to-cyan-500 py-2 text-sm font-medium text-white"
              >
                Get Started
              </Link>
            </div>
          </div>
          </motion.div>
        )}
        </AnimatePresence>
      </header>

    </>
  );
}
