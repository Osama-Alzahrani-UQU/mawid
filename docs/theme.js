(function () {
  var KEY = "mawid_theme";

  function currentTheme() {
    return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
  }

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem(KEY, theme);
    } catch (_) {}
    syncButton();
  }

  try {
    if (localStorage.getItem(KEY) === "dark") {
      document.documentElement.dataset.theme = "dark";
    }
  } catch (_) {}

  function syncButton() {
    var btn = document.getElementById("themeToggleBtn");
    if (!btn) return;
    var dark = currentTheme() === "dark";
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
    btn.setAttribute("title", dark ? "Switch to light mode" : "Switch to dark mode");
    var label = btn.querySelector(".theme-label");
    if (label) label.textContent = dark ? "Light" : "Dark";
  }

  function fallbackRipple(x, y, nextTheme) {
    var wave = document.createElement("div");
    wave.className = "theme-ripple " + (nextTheme === "dark" ? "to-dark" : "to-light");
    var endR = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    wave.style.left = x + "px";
    wave.style.top = y + "px";
    wave.style.width = endR * 2 + "px";
    wave.style.height = endR * 2 + "px";
    document.body.appendChild(wave);
    document.documentElement.classList.add("theme-smooth");
    requestAnimationFrame(function () {
      wave.classList.add("active");
      applyTheme(nextTheme);
    });
    setTimeout(function () {
      wave.remove();
      document.documentElement.classList.remove("theme-smooth");
    }, 620);
  }

  function toggle(e) {
    var btn = document.getElementById("themeToggleBtn");
    var rect = btn ? btn.getBoundingClientRect() : null;
    var x = rect ? rect.left + rect.width / 2 : (e && e.clientX) || window.innerWidth - 40;
    var y = rect ? rect.top + rect.height / 2 : (e && e.clientY) || 24;
    var next = currentTheme() === "dark" ? "light" : "dark";
    var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced || !document.startViewTransition) {
      if (reduced) {
        applyTheme(next);
      } else {
        fallbackRipple(x, y, next);
      }
      return;
    }

    var endRadius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    document.documentElement.classList.add("theme-vt");
    var transition = document.startViewTransition(function () {
      applyTheme(next);
    });
    transition.ready.then(function () {
      document.documentElement.animate(
        {
          clipPath: [
            "circle(0px at " + x + "px " + y + "px)",
            "circle(" + endRadius + "px at " + x + "px " + y + "px)",
          ],
        },
        {
          duration: 560,
          easing: "cubic-bezier(0.22, 1, 0.36, 1)",
          pseudoElement: "::view-transition-new(root)",
        }
      );
    }).catch(function () {});
    transition.finished.finally(function () {
      document.documentElement.classList.remove("theme-vt");
    });
  }

  function bind() {
    syncButton();
    var btn = document.getElementById("themeToggleBtn");
    if (btn && !btn.dataset.themeBound) {
      btn.dataset.themeBound = "1";
      btn.addEventListener("click", toggle);
    }
  }

  window.MawidTheme = { bind: bind, syncButton: syncButton, toggle: toggle };
  document.addEventListener("DOMContentLoaded", bind);
})();
