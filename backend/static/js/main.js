/**
 * main.js — shared frontend helpers for WaterWatch.
 * Handles token storage, authenticated fetch calls, and login guarding.
 */

function getToken() {
  return localStorage.getItem("ww_token");
}

function getUser() {
  const raw = localStorage.getItem("ww_user");
  return raw ? JSON.parse(raw) : null;
}

function requireAuth() {
  if (!getToken()) {
    window.location.href = "/login/";
  }
}

/**
 * Wrapper around fetch() that adds the auth token header and
 * throws a readable Error on non-2xx responses.
 */
async function apiFetch(url, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = getToken();
  if (token) headers["Authorization"] = `Token ${token}`;

  const res = await fetch(url, { ...options, headers });

  if (res.status === 401) {
    localStorage.removeItem("ww_token");
    localStorage.removeItem("ww_user");
    window.location.href = "/login/";
    return;
  }

  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await res.json() : null;

  if (!res.ok) {
    if (res.status === 404 && data?.error?.includes("profile")) {
      localStorage.removeItem("ww_token");
      localStorage.removeItem("ww_user");
      window.location.href = "/login/";
      return;
    }
    const message = data && (data.error || data.detail || (typeof data === "string" ? data : JSON.stringify(data)));
    throw new Error(message || `Request failed (${res.status})`);
  }
  return data;
}

document.addEventListener("DOMContentLoaded", () => {
  const logoutLink = document.getElementById("logoutLink");
  if (logoutLink) {
    logoutLink.addEventListener("click", (e) => {
      e.preventDefault();
      localStorage.removeItem("ww_token");
      localStorage.removeItem("ww_user");
      window.location.href = "/login/";
    });
  }
});
