// Contact positions are measured along the direction of travel in the Higgsfield model (metres).
(() => {
  const stage = document.getElementById("viewport");
  const control = document.getElementById("passage");
  const canvas = document.getElementById("truck-scene");
  const poster = document.getElementById("scene-poster");
  const count = document.getElementById("axles");
  const ticks = document.querySelectorAll(".axle-ticks i");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const film = JSON.parse(document.getElementById("crossing-frames").textContent);
  const ctx = canvas.getContext("2d");
  const image = new Image();
  let ready = false;
  let frame = -1;
  let scheduled = false;
  let manualAt = null;

  function paint(value) {
    const progress = Math.max(0, Math.min(1, value));
    const index = Math.round(progress * (film.frames - 1));
    if (index === frame && ready) return;
    // Quantize the contact readout to the same camera frame as the wheels.
    const fraction = index / (film.frames - 1);
    const shift = film.start + fraction * (film.end - film.start);
    const axles = film.axles.filter(x => x + shift <= film.sensor).length;
    count.textContent = axles + " / 5 axles";
    control.value = Math.round(progress * 100);
    control.setAttribute("aria-valuetext", axles + " of 5 axles crossed");
    ticks.forEach((tick, i) => tick.classList.toggle("on", i < axles));
    if (!ready || !ctx) return;
    const x = (index % film.columns) * film.width;
    const y = Math.floor(index / film.columns) * film.height;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, x, y, film.width, film.height, 0, 0, canvas.width, canvas.height);
    frame = index;
    poster.hidden = true;
  }

  function onScroll() {
    scheduled = false;
    if (manualAt !== null && Math.abs(window.scrollY - manualAt) < 4) return;
    if (motion.matches || !ready) return;
    const box = stage.getBoundingClientRect();
    if (box.bottom < 0 || box.top > innerHeight) return;
    manualAt = null;
    // Start before the hero leaves view. On narrow screens the scene follows the title.
    const start = Math.max(0, stage.getBoundingClientRect().top + scrollY - innerHeight * .78);
    const travel = Math.max(140, Math.min(innerHeight * .42, box.height));
    paint((scrollY - start) / travel);
  }

  function requestScroll() {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(onScroll);
    }
  }
  control.addEventListener("input", () => {
    manualAt = window.scrollY;
    paint(Number(control.value) / 100);
  });
  window.addEventListener("scroll", requestScroll, {passive: true});
  window.addEventListener("resize", requestScroll);
  motion.addEventListener("change", () => {
    manualAt = null;
    if (motion.matches) paint(0);
    else requestScroll();
  });
  image.onload = () => {
    ready = true;
    canvas.width = film.width;
    canvas.height = film.height;
    paint(Number(control.value) / 100);
    requestScroll();
  };
  image.onerror = () => {
    control.disabled = true;
    count.textContent = "Five-axle tractor-trailer";
  };
  image.src = film.image;
})();
