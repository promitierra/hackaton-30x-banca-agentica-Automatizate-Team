// Shared session, API, theme, and Sol TTS helpers across /, /login, /app, /conductor, /admin

window.BeloApp = (() => {
  const SESSION_KEY = "belo_empresas_session_v2";
  const THEME_KEY = "belo_theme_v2";
  let currentAudio = null;

  async function apiJson(url, method = "GET", body = null) {
    const opts = { method, headers: { "Content-Type": "application/json" } };
    if (body !== null) opts.body = JSON.stringify(body);
    const resp = await fetch(url, opts);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.detail || `HTTP ${resp.status}`);
    return data;
  }

  function formatColt(val) {
    const num = Number(val || 0);
    return `${Math.round(num).toLocaleString("es-CO")} COLt`;
  }

  function getSession() {
    try {
      const raw = localStorage.getItem(SESSION_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function setSession(sess) {
    localStorage.setItem(SESSION_KEY, JSON.stringify(sess));
  }

  function clearSession() {
    localStorage.removeItem(SESSION_KEY);
  }

  function requireSession(allowedRoles = null) {
    const sess = getSession();
    if (!sess || !sess.belotag) {
      window.location.href = "/login";
      return null;
    }
    if (allowedRoles && !allowedRoles.includes(sess.role)) {
      window.location.href = "/app";
      return null;
    }
    return sess;
  }

  function initTheme(btnId = "btn-theme", onChange = null) {
    const saved = localStorage.getItem(THEME_KEY) || "light";
    document.documentElement.setAttribute("data-theme", saved);
    const btn = document.getElementById(btnId);
    if (btn) {
      btn.textContent = saved === "light" ? "Modo oscuro" : "Modo claro";
      btn.addEventListener("click", () => {
        const cur = document.documentElement.getAttribute("data-theme") || "light";
        const next = cur === "light" ? "dark" : "light";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem(THEME_KEY, next);
        btn.textContent = next === "light" ? "Modo oscuro" : "Modo claro";
        if (onChange) onChange(next);
      });
    }
    return saved;
  }

  async function speakWithSol(text) {
    if (!text) return;
    if (currentAudio) {
      currentAudio.pause();
      currentAudio = null;
    }
    try {
      const resp = await fetch("/api/sol/speech", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, speed: 1.05 }),
      });
      if (!resp.ok) throw new Error("Sol TTS unavailable");
      const blob = await resp.blob();
      currentAudio = new Audio(URL.createObjectURL(blob));
      currentAudio.play().catch(() => {});
    } catch {
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.lang = "es-CO";
        window.speechSynthesis.speak(u);
      }
    }
  }

  return {
    apiJson,
    formatColt,
    getSession,
    setSession,
    clearSession,
    requireSession,
    initTheme,
    speakWithSol,
  };
})();
