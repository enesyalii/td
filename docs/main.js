(function () {
  "use strict";

  var prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  if (prefersReducedMotion.matches || !("IntersectionObserver" in window)) {
    return;
  }

  var targets = document.querySelectorAll(
    ".section-title, .section-lede, .steps li, .card, .timeline li, .note, .cta-band .btn"
  );

  if (!targets.length) {
    return;
  }

  document.documentElement.classList.add("js-reveal");

  targets.forEach(function (element, index) {
    element.setAttribute("data-reveal", "");
    // Stagger items within a row so grids animate in sequence rather than as one block.
    element.style.transitionDelay = (index % 6) * 60 + "ms";
  });

  var observer = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { rootMargin: "0px 0px -8% 0px", threshold: 0.1 }
  );

  targets.forEach(function (element) {
    observer.observe(element);
  });
})();
