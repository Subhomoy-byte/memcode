(function () {
  "use strict";

  // Copy code buttons
  document.querySelectorAll(".code-block").forEach((block) => {
    const btn = block.querySelector(".copy-btn");
    const pre = block.querySelector("pre");
    if (!btn || !pre) return;
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent || "");
        btn.textContent = "Copied";
        btn.classList.add("copied");
        setTimeout(() => {
          btn.textContent = "Copy";
          btn.classList.remove("copied");
        }, 1400);
      } catch {
        btn.textContent = "Select text";
        setTimeout(() => (btn.textContent = "Copy"), 1400);
      }
    });
  });

  // Live sidebar search filter + '/' keyboard shortcut
  const searchInput = document.getElementById("docs-search");
  const navItems = Array.from(document.querySelectorAll(".docs-sidebar .nav-item"));
  const navGroups = Array.from(document.querySelectorAll(".docs-sidebar .nav-group"));
  const emptyNote = document.getElementById("search-empty");

  function applyFilter() {
    const q = (searchInput?.value || "").trim().toLowerCase();
    let visibleCount = 0;
    navItems.forEach((item) => {
      const hay = `${item.textContent || ""} ${item.dataset.search || ""}`.toLowerCase();
      const match = !q || hay.includes(q);
      item.classList.toggle("hidden-by-filter", !match);
      if (match) visibleCount++;
    });
    navGroups.forEach((grp) => {
      const anyVisible = grp.querySelector(".nav-item:not(.hidden-by-filter)");
      grp.style.display = anyVisible ? "" : "none";
    });
    if (emptyNote) emptyNote.style.display = visibleCount === 0 ? "block" : "none";
  }

  searchInput?.addEventListener("input", applyFilter);
  window.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== searchInput && document.activeElement?.tagName !== "INPUT") {
      e.preventDefault();
      searchInput?.focus();
    } else if (e.key === "Escape" && document.activeElement === searchInput) {
      searchInput.value = "";
      applyFilter();
      searchInput.blur();
    }
  });

  // Scrollspy for left sidebar and right TOC
  const sections = Array.from(document.querySelectorAll(".doc-section"));
  const tocLinks = Array.from(document.querySelectorAll(".toc-link"));

  function setActive(id) {
    navItems.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${id}`));
    tocLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${id}`));
  }

  if ("IntersectionObserver" in window && sections.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((en) => en.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible.length) setActive(visible[0].target.id);
      },
      { rootMargin: "-90px 0px -65% 0px", threshold: 0 }
    );
    sections.forEach((s) => observer.observe(s));
  }

  // Mobile sidebar drawer
  const sidebar = document.getElementById("docs-sidebar");
  const mobileBtn = document.getElementById("mobile-toc-btn");
  mobileBtn?.addEventListener("click", () => sidebar?.classList.toggle("open"));
  navItems.forEach((a) => a.addEventListener("click", () => sidebar?.classList.remove("open")));
})();
