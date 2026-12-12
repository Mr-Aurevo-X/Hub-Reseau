/**
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 Mr-Aurevo-X
 */
/**
 * Hub-Reseau shared JS helpers — native in-hub only (no iframe shim).
 */
export function apiNs(ns) {
  const a = window.pywebview && window.pywebview.api;
  if (!ns) return a;
  const parts = String(ns).split(".");
  let cur = a;
  for (const p of parts) {
    if (!cur) return null;
    cur = cur[p];
  }
  return cur;
}

export function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
