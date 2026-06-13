export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "dev-secret-change-in-production";

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "X-API-Key": API_KEY,
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...options.headers,
    },
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || `Request failed: ${res.status}`);
  }
  return res.json();
}

export function pageImageUrl(docId: string, pageNumber: number): string {
  return `${API_BASE}/api/pages/${docId}/${pageNumber}/image`;
}
