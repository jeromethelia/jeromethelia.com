(() => {
  // Mobile menu
  const toggle = document.querySelector(".menu-toggle");
  if (toggle) toggle.addEventListener("click", () => {
    const open = document.body.classList.toggle("menu-open");
    toggle.setAttribute("aria-expanded", open);
  });

  // Homepage slideshow
  const slides = [...document.querySelectorAll(".slide")];
  if (slides.length > 1) {
    const n = slides.length;
    let i = 0, timer;
    const load = (s) => { if (s.dataset.src) { s.src = s.dataset.src; delete s.dataset.src; } };
    const go = (d) => {
      slides[i].classList.remove("on");
      i = (i + d + n) % n;
      load(slides[i]);
      slides[i].classList.add("on");
      load(slides[(i + 1) % n]);
      load(slides[(i - 1 + n) % n]);
    };
    // Auto-advance; any manual move restarts the clock so the slide you chose stays up.
    const start = () => { clearInterval(timer); timer = setInterval(() => go(1), 4500); };
    load(slides[1]); load(slides[n - 1]);
    start();
    document.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") { go(1); start(); }
      if (e.key === "ArrowLeft") { go(-1); start(); }
    });
  }

  // Lightbox: stills and videos, grouped per project
  const lb = document.querySelector(".lightbox");
  if (!lb) return;
  const stage = lb.querySelector(".lb-stage");
  let group = [], idx = 0;

  const show = () => {
    const t = group[idx];
    stage.innerHTML = "";
    if (t.dataset.embed) {
      const f = document.createElement("iframe");
      f.src = t.dataset.embed;
      f.allow = "autoplay; fullscreen; picture-in-picture";
      f.allowFullscreen = true;
      stage.append(f);
    } else {
      const img = new Image();
      img.src = t.dataset.full;
      img.alt = t.querySelector("img")?.alt || "";
      stage.append(img);
    }
  };
  const open = (tile) => {
    group = [...tile.closest(".project-media").querySelectorAll(".tile")];
    idx = group.indexOf(tile);
    lb.classList.toggle("single", group.length < 2);
    lb.hidden = false;
    document.body.style.overflow = "hidden";
    show();
  };
  const close = () => {
    lb.hidden = true; stage.innerHTML = ""; document.body.style.overflow = "";
  };
  const step = (d) => { idx = (idx + d + group.length) % group.length; show(); };

  document.addEventListener("click", (e) => {
    const tile = e.target.closest(".tile");
    if (tile) { e.preventDefault(); open(tile); }
  });
  lb.querySelector(".lb-close").onclick = close;
  lb.querySelector(".lb-prev").onclick = () => step(-1);
  lb.querySelector(".lb-next").onclick = () => step(1);
  lb.addEventListener("click", (e) => { if (e.target === lb || e.target === stage) close(); });
  document.addEventListener("keydown", (e) => {
    if (lb.hidden) return;
    if (e.key === "Escape") close();
    if (e.key === "ArrowLeft") step(-1);
    if (e.key === "ArrowRight") step(1);
  });
  let x0 = null;
  lb.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  lb.addEventListener("touchend", (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
    x0 = null;
  });
})();
