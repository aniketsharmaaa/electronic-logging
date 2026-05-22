const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function planTrip(payload) {
  const response = await fetch(`${API_URL}/api/trips/plan/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Unable to calculate this trip.");
  }
  return data;
}
