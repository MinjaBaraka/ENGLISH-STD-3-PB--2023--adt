/* Compact reader controls for the exported runtime, without changing its media handlers. */
(function () {
  "use strict";
  if (document.getElementById("adt-mobile-accessibility")) return;

  var mobile = window.matchMedia("(max-width: 767.98px)");
  var dock, tools, trigger, dialog, grid;
  var scheduled = false;
  var nativePanels = new Set();
  var panelReturnFocus = null;
  var restoreFocus = false;
  var features = [
    { icon: "book-open", label: "Glossary" },
    { icon: "volume", label: "Text to speech" },
    { icon: "hand", label: "Sign language" },
    { icon: "languages", label: "Language" },
    { icon: "settings", label: "Settings" }
  ];

  function nativeButton(feature) {
    if (!tools) return null;
    return Array.from(tools.querySelectorAll("button[data-dock-trigger]")).find(function (button) {
      return button.querySelector('svg[class*="lucide-' + feature.icon + '"]');
    });
  }

  function closeDrawer() {
    if (dialog && dialog.open) dialog.close();
  }

  function fillDrawer() {
    grid.replaceChildren();
    features.forEach(function (feature) {
      var source = nativeButton(feature);
      if (!source) return;
      var button = document.createElement("button");
      button.type = "button";
      button.className = "adt-mobile-feature";
      button.disabled = source.disabled;
      button.setAttribute("aria-pressed", String(
        source.getAttribute("aria-pressed") === "true" ||
        feature.icon === "volume" && /^Deactivate/.test(source.getAttribute("aria-label") || "")
      ));
      var icon = source.querySelector("svg").cloneNode(true);
      icon.setAttribute("aria-hidden", "true");
      button.appendChild(icon);
      var label = document.createElement("span");
      label.textContent = feature.label;
      button.appendChild(label);
      button.addEventListener("click", function () {
        // Dispatch to the existing control in the same user gesture. This keeps
        // the browser's media permission and the independent playback helpers.
        closeDrawer();
        restoreFocus = true;
        var current = nativeButton(feature);
        if (current) current.click();
      });
      grid.appendChild(button);
    });
  }

  function makeDrawer() {
    dialog = document.createElement("dialog");
    dialog.id = "adt-mobile-accessibility";
    dialog.setAttribute("aria-labelledby", "adt-mobile-accessibility-title");
    dialog.innerHTML = '<button type="button" class="adt-mobile-drag-handle" aria-label="Drag down to close"><span></span></button>' +
      '<h2 id="adt-mobile-accessibility-title">Accessibility menu</h2><div class="adt-mobile-feature-grid"></div>';
    grid = dialog.querySelector(".adt-mobile-feature-grid");
    document.body.appendChild(dialog);
    dialog.addEventListener("close", function () {
      document.documentElement.removeAttribute("data-adt-mobile-drawer-open");
      trigger.setAttribute("aria-expanded", "false");
      dialog.style.removeProperty("transform");
      if (mobile.matches) trigger.focus({ preventScroll: true });
    });
    dialog.addEventListener("keydown", function (event) {
      if (event.key !== "Tab") return;
      var buttons = Array.from(dialog.querySelectorAll("button:not(:disabled)"));
      var first = buttons[0], last = buttons[buttons.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    });
    var outsideStart = false;
    function outside(event) {
      var rect = dialog.getBoundingClientRect();
      return event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom;
    }
    dialog.addEventListener("pointerdown", function (event) { outsideStart = outside(event); });
    dialog.addEventListener("click", function (event) {
      if (outsideStart && outside(event)) closeDrawer();
      outsideStart = false;
    });

    var handle = dialog.querySelector(".adt-mobile-drag-handle");
    var startY = null, distance = 0, dragged = false;
    handle.addEventListener("pointerdown", function (event) {
      if (event.button !== 0) return;
      startY = event.clientY;
      distance = 0;
      dragged = false;
      handle.setPointerCapture(event.pointerId);
    });
    handle.addEventListener("pointermove", function (event) {
      if (startY === null) return;
      distance = Math.max(0, event.clientY - startY);
      dragged = dragged || distance > 5;
      dialog.style.transform = "translateY(" + distance + "px)";
    });
    handle.addEventListener("pointerup", function () {
      startY = null;
      dialog.style.removeProperty("transform");
      if (distance >= 48) closeDrawer();
    });
    handle.addEventListener("pointercancel", function () {
      startY = null;
      dialog.style.removeProperty("transform");
    });
    handle.addEventListener("click", function (event) { if (!dragged || event.detail === 0) closeDrawer(); });
  }

  function activeMenuButton() {
    return dock && Array.from(dock.querySelectorAll('button[aria-pressed="true"]')).find(function (button) {
      return button.querySelector(".lucide-list, .lucide-book-open, .lucide-languages, .lucide-settings");
    });
  }

  function enhanceNativePanels() {
    var present = new Set();
    document.querySelectorAll('#interface-container [data-slot="popover-content"]').forEach(function (panel) {
      if (panel.querySelector('[aria-label="Read aloud controls"]')) {
        panel.setAttribute("data-adt-mobile-audio-panel", "");
        panel.parentElement.setAttribute("data-adt-mobile-audio-positioner", "");
      }
      var body = Array.from(panel.children).find(function (child) {
        return typeof child.className === "string" && child.className.indexOf("--dock-width") !== -1;
      });
      if (!body) return;
      present.add(panel);
      if (panel.hasAttribute("data-adt-mobile-panel")) return;
      panel.setAttribute("data-adt-mobile-panel", "");
      panel.parentElement.setAttribute("data-adt-mobile-panel-positioner", "");
      body.setAttribute("data-adt-mobile-panel-body", "");
      var heading = body.querySelector("h2, h3, h4");
      var active = activeMenuButton();
      panelReturnFocus = active && active.querySelector(".lucide-list") ? active : trigger;
      var name = heading ? heading.textContent.trim() : active && active.getAttribute("aria-label") || "Menu";
      if (!panel.hasAttribute("aria-label") && !panel.hasAttribute("aria-labelledby")) {
        panel.setAttribute("aria-label", name);
      }
      if (!heading) {
        var title = document.createElement("div");
        title.className = "adt-mobile-panel-title";
        title.textContent = name;
        panel.insertBefore(title, body);
      }
      var close = document.createElement("button");
      close.type = "button";
      close.className = "adt-mobile-panel-close";
      close.setAttribute("aria-label", "Close " + name);
      close.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><path d="m6 6 12 12M18 6 6 18"/></svg>';
      close.addEventListener("click", function () {
        restoreFocus = true;
        var source = activeMenuButton();
        if (source) source.click();
      });
      panel.appendChild(close);
    });
    if (mobile.matches && nativePanels.size && !present.size && restoreFocus) {
      restoreFocus = false;
      (panelReturnFocus || trigger).focus({ preventScroll: true });
    }
    nativePanels = present;
  }

  function install() {
    scheduled = false;
    var nav = document.getElementById("nav-container");
    if (!nav) return;
    var main = nav.querySelector('button[data-dock-trigger] .lucide-list');
    var next = nav.querySelector('button[data-dock-trigger] .lucide-chevron-right');
    var settings = nav.querySelector('button[data-dock-trigger] .lucide-settings');
    if (!main || !next || !settings) return;
    dock = main.closest('[role="group"]');
    tools = settings.closest("button").parentElement;
    document.documentElement.toggleAttribute("data-adt-has-activity-controls",
      Array.from(nav.querySelectorAll('[aria-label="Reader controls"]')).some(function (group) { return group !== dock; })
    );
    if (!dock.hasAttribute("data-adt-responsive-dock")) {
      dock.setAttribute("data-adt-responsive-dock", "");
      main.closest("button").parentElement.setAttribute("data-adt-dock-contents", "");
      next.closest("button").parentElement.parentElement.setAttribute("data-adt-dock-pages", "");
      tools.setAttribute("data-adt-dock-tools", "");
    }
    if (!trigger) {
      trigger = document.createElement("button");
      trigger.type = "button";
      trigger.className = "adt-mobile-menu-trigger";
      trigger.setAttribute("aria-label", "Accessibility menu");
      trigger.setAttribute("aria-haspopup", "dialog");
      trigger.setAttribute("aria-controls", "adt-mobile-accessibility");
      trigger.setAttribute("aria-expanded", "false");
      trigger.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>';
      makeDrawer();
      trigger.addEventListener("click", function () {
        var active = activeMenuButton();
        if (active) active.click();
        fillDrawer();
        dialog.classList.toggle("dark", nav.classList.contains("dark"));
        dialog.showModal();
        document.documentElement.setAttribute("data-adt-mobile-drawer-open", "");
        trigger.setAttribute("aria-expanded", "true");
        var first = grid.querySelector("button:not(:disabled)");
        if (first) first.focus();
      });
    }
    if (!tools.contains(trigger)) tools.appendChild(trigger);
    enhanceNativePanels();
  }

  function schedule() {
    if (!scheduled) { scheduled = true; window.requestAnimationFrame(install); }
  }
  new MutationObserver(schedule).observe(document.documentElement, { childList: true, subtree: true });
  mobile.addEventListener("change", function () {
    if (!mobile.matches) {
      var wasOpen = dialog && dialog.open;
      closeDrawer();
      if (wasOpen || document.activeElement === trigger) {
        var settings = nativeButton(features[4]);
        if (settings) settings.focus({ preventScroll: true });
      }
    }
    schedule();
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && mobile.matches && nativePanels.size) restoreFocus = true;
  }, true);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", schedule, { once: true });
  else schedule();
})();
