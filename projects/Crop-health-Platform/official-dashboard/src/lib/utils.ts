import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDiseaseName(raw?: string | null): string {
  if (!raw) return "No disease detected";
  let name = raw.trim();
  if (!name || name.toLowerCase().startsWith("no disease") || name.toLowerCase() === "none") {
    return "No disease detected";
  }
  if (name.includes("___")) {
    const parts = name.split("___");
    name = parts[1] || parts[0];
  }
  name = name.replace(/_/g, " ");
  name = name.replace(/\(maize\)/gi, "").trim();
  return name
    .split(/\s+/)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

