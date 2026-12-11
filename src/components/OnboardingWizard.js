import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Shield, BrainCircuit, Activity, Check } from "lucide-react";

const steps = [
  {
    title: "Welcome to Cloud Guardian AI",
    desc: "Your intelligent cloud security companion. We monitor your infrastructure 24/7 using advanced machine learning models.",
    icon: <Shield size={40} className="indigo" />
  },
  {
    title: "AI-Driven Threat Detection",
    desc: "Our Isolation Forest engine detects anomalies in your EC2 traffic in real-time, preventing breaches before they happen.",
    icon: <BrainCircuit size={40} className="amber" />
  },
  {
    title: "Automated Cost Optimization",
    desc: "The temporal engine predicts your idle hours and safely powers down non-critical instances to save you money.",
    icon: <Activity size={40} className="green" />
  }
];

export default function OnboardingWizard() {
  const [isOpen, setIsOpen] = useState(false);
  const [step, setStep] = useState(0);

  useEffect(() => {
    const hasSeen = localStorage.getItem("cg_onboarding_seen");
    const token = localStorage.getItem("token");
    if (token && !hasSeen) {
      setIsOpen(true);
    }
  }, []);

  const handleNext = () => {
    if (step < steps.length - 1) {
      setStep(s => s + 1);
    } else {
      setIsOpen(false);
      localStorage.setItem("cg_onboarding_seen", "true");
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        style={{
          position: "fixed", top: 0, left: 0, width: "100%", height: "100%",
          background: "rgba(0,0,0,0.6)", backdropFilter: "blur(4px)",
          display: "flex", justifyContent: "center", alignItems: "center",
          zIndex: 9999
        }}
      >
        <motion.div
          initial={{ y: 50, opacity: 0, scale: 0.95 }}
          animate={{ y: 0, opacity: 1, scale: 1 }}
          exit={{ y: 20, opacity: 0, scale: 0.95 }}
          style={{
            background: "var(--surface-1)", padding: 40, borderRadius: 16,
            width: "90%", maxWidth: 460, border: "1px solid var(--border)",
            boxShadow: "0 20px 40px rgba(0,0,0,0.2)", textAlign: "center"
          }}
        >
          <div style={{ marginBottom: 24, display: "flex", justifyContent: "center" }}>
            {steps[step].icon}
          </div>
          <h2 style={{ fontSize: 24, fontWeight: 700, color: "var(--text)", marginBottom: 12 }}>
            {steps[step].title}
          </h2>
          <p style={{ fontSize: 15, color: "var(--text-2)", lineHeight: 1.6, marginBottom: 32 }}>
            {steps[step].desc}
          </p>
          
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", gap: 8 }}>
              {steps.map((_, i) => (
                <div key={i} style={{
                  width: i === step ? 24 : 8, height: 8, borderRadius: 4,
                  background: i === step ? "var(--indigo)" : "var(--surface-3)",
                  transition: "all 0.3s ease"
                }} />
              ))}
            </div>
            <button className="primary-btn" onClick={handleNext} style={{ padding: "10px 24px", display: "flex", alignItems: "center", gap: 8, border: "none", cursor: "pointer", borderRadius: "8px", background: "var(--blue)", color: "white", fontWeight: 600 }}>
              {step === steps.length - 1 ? <><Check size={16} /> Get Started</> : "Next"}
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}
