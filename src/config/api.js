export const API_BASE = process.env.REACT_APP_API_BASE || "";

export function isDemoModeActive() {
  return (
    !API_BASE ||
    (typeof window !== "undefined" &&
      window.localStorage?.getItem("cg_demo_mode") === "true")
  );
}

export const IS_DEMO_MODE = isDemoModeActive();

export const DEFAULT_ACCOUNT_ID =
  process.env.REACT_APP_DEFAULT_ACCOUNT_ID || "demo-account-001";
