import { useEffect, useState } from "react";
import { CheckCircle, XCircle, AlertTriangle, Info, X } from "lucide-react";

// ── Pub-sub channel ──────────────────────────────────────────
let _listeners = [];
let _idCounter = 0;

function emit(type, title, message) {
  const id = ++_idCounter;
  _listeners.forEach(fn => fn({ id, type, title, message }));
  return id;
}

export const toast = {
  success: (title, message) => emit("success", title, message),
  error:   (title, message) => emit("error",   title, message),
  warning: (title, message) => emit("warning", title, message),
  info:    (title, message) => emit("info",    title, message),
};

const ICONS = {
  success: <CheckCircle  size={16} />,
  error:   <XCircle      size={16} />,
  warning: <AlertTriangle size={16} />,
  info:    <Info          size={16} />,
};

const DURATION = 4500;

// ── ToastContainer ───────────────────────────────────────────
export function ToastContainer() {
  const [items, setItems] = useState([]);

  useEffect(() => {
    const handler = (item) => {
      setItems(prev => [...prev, item]);
      setTimeout(() => {
        setItems(prev => prev.filter(t => t.id !== item.id));
      }, DURATION);
    };
    _listeners.push(handler);
    return () => { _listeners = _listeners.filter(l => l !== handler); };
  }, []);

  const dismiss = (id) => setItems(prev => prev.filter(t => t.id !== id));

  if (items.length === 0) return null;

  return (
    <div className="toast-container" role="region" aria-live="polite" aria-label="Notifications">
      {items.map(item => (
        <div key={item.id} className={`toast ${item.type}`} role="alert">
          <span className="toast-icon">{ICONS[item.type]}</span>
          <div className="toast-content">
            {item.title   && <p className="toast-title">{item.title}</p>}
            {item.message && <p className="toast-message">{item.message}</p>}
          </div>
          <button className="toast-close" onClick={() => dismiss(item.id)} aria-label="Dismiss">
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
