const useMock = import.meta.env.VITE_USE_MOCK !== "false";

// VITE_FEATURE_REASSIGN: "false" hides the Lead's Reassign control and anything else (unset, empty,
// "true", another word) shows it, with the mock on or off (#394). The flag only hides the control;
// the service still refuses a non-Lead.
const featureReassign = import.meta.env.VITE_FEATURE_REASSIGN !== "false";

export const config = {
  useMock,
  featureReassign,
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || "/api",
  pollIntervalMs:
    Number(import.meta.env.VITE_POLL_INTERVAL_MS) > 0
      ? Number(import.meta.env.VITE_POLL_INTERVAL_MS)
      : 3000,
};
