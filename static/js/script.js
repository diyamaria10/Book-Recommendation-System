// BookHaven — Soft theme switcher + smooth no-reload genre filtering

document.addEventListener("DOMContentLoaded", () => {
  // 1. Pastel theme swatch switcher (saved in localStorage)
  const themeButtons = document.querySelectorAll("[data-set-theme]");
  function syncThemeDots() {
    const current = document.documentElement.getAttribute("data-theme") || "blush";
    themeButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-set-theme") === current);
    });
  }
  themeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.getAttribute("data-set-theme");
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("bookhaven-theme", next); } catch (e) {}
      syncThemeDots();
    });
  });
  syncThemeDots();

  // 2. Smooth no-reload genre filtering via Flask's /genre/<genre> route
  const genreLinks = document.querySelectorAll(".genre-card[data-genre-link]");
  const exploreSection = document.getElementById("explore");
  if (!genreLinks.length || !exploreSection) return;

  genreLinks.forEach((link) => {
    link.addEventListener("click", async (event) => {
      event.preventDefault();
      const targetUrl = link.getAttribute("href").split("#")[0];

      try {
        const response = await fetch(targetUrl);
        if (!response.ok) throw new Error("Request failed");

        const htmlText = await response.text();
        const doc = new DOMParser().parseFromString(htmlText, "text/html");
        const newExplore = doc.getElementById("explore");

        if (newExplore) {
          exploreSection.innerHTML = newExplore.innerHTML;
          genreLinks.forEach((item) => item.classList.remove("active"));
          link.classList.add("active");
          window.history.pushState({}, "", targetUrl);
          exploreSection.scrollIntoView({ behavior: "smooth" });
        }
      } catch (err) {
        window.location.href = targetUrl;
      }
    });
  });
});