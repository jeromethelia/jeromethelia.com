(() => {
  // Mobile menu
  const toggle = document.querySelector(".menu-toggle");
  if (toggle) toggle.addEventListener("click", () => {
    const open = document.body.classList.toggle("menu-open");
    toggle.setAttribute("aria-expanded", open);
  });

  // Homepage slideshow: a random project's stills play in order, then another random project.
  // Every group plays once before any repeats; the groups come from content/home.yml.
  const stageEl = document.querySelector(".slideshow");
  const data = document.getElementById("slideshow-groups");
  if (stageEl && data) {
    const groups = JSON.parse(data.textContent);
    const shuffle = (a) => {
      for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; }
      return a;
    };
    // Groups are dealt in shuffled rounds. The half of the groups seen at the end of one round
    // go to the back of the next, so a project never comes back soon after it played.
    let deck = [], recent = [];
    const nextGroup = () => {
      if (!deck.length) {
        const fresh = groups.filter((g) => !recent.includes(g));
        deck = shuffle(fresh).concat(shuffle(recent.slice()));
        recent = [];
      }
      const g = deck.shift();
      recent.push(g);
      if (recent.length > Math.floor(groups.length / 2)) recent.shift();
      return g;
    };
    const played = [];                      // every slide shown so far, so the left arrow can go back
    const fill = (upTo) => { while (played.length <= upTo) played.push(...nextGroup()); };
    const imgs = new Map();
    const el = (k) => {
      fill(k);
      if (!imgs.has(k)) {
        const img = new Image();
        img.className = "slide"; img.alt = ""; img.src = played[k];
        stageEl.append(img); imgs.set(k, img);
      }
      return imgs.get(k);
    };
    let i = 0, timer;
    el(0).classList.add("on");
    el(1);                                  // preload the next one
    const go = (d) => {
      if (i + d < 0) return;
      el(i).classList.remove("on");
      i += d;
      el(i).classList.add("on");
      el(i + 1);
      // Keep the page light: drop slides well behind us (they're re-created if you go back).
      for (const [k, img] of imgs) if (k < i - 2) { img.remove(); imgs.delete(k); }
    };
    // Auto-advance; any manual move restarts the clock so the slide you chose stays up.
    const start = () => { clearInterval(timer); timer = setInterval(() => go(1), 4500); };
    start();
    const move = (d) => { go(d); start(); };
    document.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") move(1);
      if (e.key === "ArrowLeft") move(-1);
    });
    // On-screen arrows, plus swipe on phones.
    for (const [sel, d] of [[".ss-prev", -1], [".ss-next", 1]]) {
      const b = document.querySelector(sel);
      if (b) { b.hidden = false; b.addEventListener("click", () => move(d)); }
    }
    let sx = null;
    stageEl.addEventListener("touchstart", (e) => { sx = e.touches[0].clientX; }, { passive: true });
    stageEl.addEventListener("touchend", (e) => {
      if (sx === null) return;
      const dx = e.changedTouches[0].clientX - sx;
      sx = null;
      if (Math.abs(dx) > 50) { e.preventDefault(); move(dx < 0 ? 1 : -1); }
    });
  }

  // Film/TV filter buttons: show only one category; "All" brings back the normal order.
  // The choice is kept in the address (?show=...) so Back and shared links keep it.
  const filterBar = document.querySelector(".filters");
  if (filterBar) {
    const buttons = [...filterBar.querySelectorAll("button")];
    const apply = (key) => {
      if (!buttons.some((b) => b.dataset.filter === key)) key = "";
      buttons.forEach((b) => b.setAttribute("aria-pressed", b.dataset.filter === key));
      document.querySelectorAll(".project").forEach((p) => { p.hidden = !!key && p.dataset.category !== key; });
      return key;
    };
    apply(new URLSearchParams(location.search).get("show") || "");
    filterBar.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      const key = apply(b.dataset.filter);
      const url = new URL(location.href);
      key ? url.searchParams.set("show", key) : url.searchParams.delete("show");
      history.replaceState(null, "", url);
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
