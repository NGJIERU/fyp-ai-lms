const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "";

if (!API_BASE) {
  console.warn("NEXT_PUBLIC_API_BASE_URL is not set");
}

async function request(path: string, options?: RequestInit): Promise<Response> {
  // Auto-include auth token if available
  const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;

  const isFormData = options?.body instanceof FormData;
  const headers: HeadersInit = {
    ...(!isFormData && { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options?.headers ?? {}),
  };

  // Handle double-slash issues or double-prefixing
  // If API_BASE is /api/v1 and path starts with /api/v1, strip one
  let url = `${API_BASE}${path}`;
  if (API_BASE && path.startsWith(API_BASE)) {
    url = path; // Path already includes base
  }

  const res = await fetch(url, {
    ...options,
    headers,
  });

  if (!res.ok) {
    throw new Error(await errorMessage(res));
  }
  return res;
}

async function errorMessage(res: Response): Promise<string> {
  const bodyText = await res.text();
  if (res.headers.get("content-type")?.includes("application/json") && bodyText) {
    try {
      const data = JSON.parse(bodyText) as { detail?: string };
      if (data?.detail) return data.detail;
    } catch {
      // ignore JSON parse errors
    }
  }
  return res.statusText || "Request failed";
}

/** Fetch a file that needs the user's login. */
export async function apiDownload(path: string): Promise<Blob> {
  return (await request(path)).blob();
}

/** Save a file to the user's computer. */
export function saveFile(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Shown in a tab. Everything else is saved instead: an uploaded web page opened
// here would run as part of this site and could read the user's login.
const VIEWABLE_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
  "image/gif",
  "image/webp",
  "video/mp4",
  "text/plain",
];

/** Open a file that needs the user's login: in a new tab if it is safe to show, otherwise save it. */
export async function openFile(path: string): Promise<void> {
  // Opened before the download, because browsers block tabs that open later
  const tab = window.open("", "_blank");
  try {
    const res = await request(path);
    const blob = await res.blob();
    if (tab && VIEWABLE_TYPES.includes(blob.type.split(";")[0])) {
      tab.location.href = URL.createObjectURL(blob);
    } else {
      tab?.close();
      saveFile(blob, fileName(res));
    }
  } catch (err) {
    tab?.close();
    throw err;
  }
}

function fileName(res: Response): string {
  const header = res.headers.get("content-disposition") ?? "";
  const encoded = header.match(/filename\*=utf-8''([^;]+)/i)?.[1];
  return encoded ? decodeURIComponent(encoded) : header.match(/filename="([^"]+)"/)?.[1] ?? "file";
}

export async function apiFetch<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await request(path, options);
  const isJson = (res.headers.get("content-type") ?? "").includes("application/json");
  const bodyText = await res.text();

  if (!bodyText.trim()) {
    return undefined as T;
  }

  if (isJson) {
    try {
      return JSON.parse(bodyText) as T;
    } catch {
      // ignore JSON parse errors
    }
  }

  return undefined as T;
}
