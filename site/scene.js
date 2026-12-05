// Move the truck a few wheel widths at most. Scrolling stays native.
(() => {
  const truck = document.getElementById("truck-profile");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  let queued = false;
  function position() {
    queued = false;
    const travel = Math.min(window.innerWidth * .034, 46);
    const progress = Math.min(1, Math.max(0, window.scrollY / Math.max(1, Math.min(240, document.documentElement.scrollHeight - window.innerHeight))));
    truck.style.transform = reduce.matches ? "none" : "translateX(" + progress * travel + "px)";
  }
  function update() {
    if (!queued) {
      queued = true;
      requestAnimationFrame(position);
    }
  }
  addEventListener("scroll", update, {passive: true});
  addEventListener("resize", update);
  reduce.addEventListener("change", update);
  position();
})();
