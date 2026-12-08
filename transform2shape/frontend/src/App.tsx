import { BrowserRouter, Route, Routes } from "react-router-dom";
import { MotionConfig } from "framer-motion";
import Landing from "./pages/Landing";
import Product from "./pages/Product";
import Features from "./pages/Features";
import Showcase from "./pages/Showcase";
import Studio from "./pages/Studio";
import Creations from "./pages/Creations";
import HowItWorks from "./pages/HowItWorks";
import NotFound from "./pages/NotFound";
import Login from "./pages/Login";
import InteractionLayer from "./components/ui/InteractionLayer";

export default function App() {
  return (
    <BrowserRouter>
      <MotionConfig reducedMotion="user">
        <InteractionLayer />
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/home" element={<Landing />} />
          <Route path="/product" element={<Product />} />
          <Route path="/features" element={<Features />} />
          <Route path="/showcase" element={<Showcase />} />
          <Route path="/studio" element={<Studio />} />
          <Route path="/creations" element={<Creations />} />
          <Route path="/how-it-works" element={<HowItWorks />} />
          <Route path="/login" element={<Login />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </MotionConfig>
    </BrowserRouter>
  );
}
