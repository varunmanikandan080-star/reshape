import { Link } from "react-router-dom";
import Navbar from "../components/layout/Navbar";

export default function NotFound() {
  return (
    <div className="min-h-screen bg-[#07080d] text-white flex flex-col">
      <Navbar />
      <main className="flex-1 flex flex-col items-center justify-center p-6 text-center space-y-4">
        <p className="font-mono text-xs tracking-widest text-cyan-300">404</p>
        <h1 className="font-display text-4xl font-bold">Page not found</h1>
        <p className="text-sm text-slate-400">The page you requested does not exist.</p>
        <Link
          to="/home"
          className="rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 px-5 py-2.5 text-sm font-medium text-white"
        >
          Back to Home
        </Link>
      </main>
    </div>
  );
}
