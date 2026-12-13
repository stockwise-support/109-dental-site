(function () {
  "use strict";

  var nav = document.querySelector("[data-nav]");
  if (document.querySelector(".sticky-bar")) {
    function updateBar() {
      document.body.classList.toggle("scrolled", window.scrollY > 420);
    }
    updateBar();
    window.addEventListener("scroll", updateBar, {passive:true});
  }
  var toggle = document.querySelector("[data-nav-toggle]");
  var yearNodes = document.querySelectorAll("[data-year]");
  var form = document.querySelector("[data-booking-form]");
  if (form && "IntersectionObserver" in window) {
    new IntersectionObserver(function (entries) {
      document.body.classList.toggle("form-visible", entries[0].isIntersecting);
    }).observe(form);
  }

  yearNodes.forEach(function (node) {
    node.textContent = String(new Date().getFullYear());
  });

  var disclosure = document.querySelector("[data-submenu-toggle]");
  if (toggle && nav) {
    var submenu = disclosure && disclosure.nextElementSibling;
    function setServices(open) {
      if (!submenu) return;
      submenu.hidden = !open;
      disclosure.setAttribute("aria-expanded", String(open));
      disclosure.setAttribute("aria-label", open ? "Hide services" : "Show services");
    }
    function closeMenu() {
      setServices(false);
      nav.classList.remove("is-open");
      document.body.classList.remove("nav-open");
      toggle.setAttribute("aria-expanded", "false");
    }
    toggle.addEventListener("click", function () {
      if (nav.classList.contains("is-open")) return closeMenu();
      nav.classList.add("is-open");
      document.body.classList.add("nav-open");
      toggle.setAttribute("aria-expanded", "true");
      nav.querySelector("a").focus({preventScroll:true});
    });
    if (disclosure) {
      disclosure.addEventListener("click", function () { setServices(submenu.hidden); });
      window.matchMedia("(max-width: 960px)").addEventListener("change", closeMenu);
    }
    nav.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", closeMenu);
    });
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      if (submenu && !submenu.hidden) {
        setServices(false);
        disclosure.focus();
      } else if (nav.classList.contains("is-open")) {
        closeMenu();
        toggle.focus();
      } else if (welcome && !welcome.hidden) {
        hideInvitation();
      }
    });
    function dismissMenus(event) {
      if (!nav.contains(event.target) && !toggle.contains(event.target)) closeMenu();
      else if (disclosure && !disclosure.parentElement.contains(event.target)) setServices(false);
    }
    document.addEventListener("click", dismissMenus);
    document.addEventListener("focusin", dismissMenus);
  }

  var tour = document.querySelector("[data-tour]");
  if (tour) {
    var controls = document.querySelector(".tour-controls");
    var frames = tour.querySelectorAll(".tour-slide");
    var frame = 0;
    function showFrame(step) {
      frames[frame].classList.remove("is-current");
      frames[frame].setAttribute("aria-hidden", "true");
      frame = (frame + step + frames.length) % frames.length;
      frames[frame].classList.add("is-current");
      frames[frame].removeAttribute("aria-hidden");
      controls.querySelector("[data-tour-caption]").textContent =
        String(frame + 1).padStart(2, "0") + " / " + String(frames.length).padStart(2, "0") +
        "   " + frames[frame].dataset.caption;
    }
    controls.querySelectorAll("[data-step]").forEach(function (button) {
      button.addEventListener("click", function () { showFrame(Number(button.dataset.step)); });
    });
    controls.hidden = false;
    var touchStart;
    tour.parentElement.addEventListener("touchstart", function (event) {
      touchStart = event.touches.length === 1 ? event.touches[0] : null;
    }, {passive:true});
    tour.parentElement.addEventListener("touchend", function (event) {
      if (!touchStart) return;
      var dx = event.changedTouches[0].clientX - touchStart.clientX;
      var dy = event.changedTouches[0].clientY - touchStart.clientY;
      if (Math.abs(dx) > 55 && Math.abs(dx) > 2 * Math.abs(dy)) showFrame(dx < 0 ? 1 : -1);
      touchStart = null;
    }, {passive:true});
  }

  var search = document.querySelector("[data-service-search]");
  if (search) {
    var input = search.querySelector("input");
    var groups = document.querySelectorAll(".care-group");
    var normalize = function (value) {
      return value.toLowerCase().replace(/[’']/g, "").replace(/[^a-z0-9]+/g," ").trim().replace(/([a-z]{3,})s\b/g, "$1");
    };
    function filterServices() {
      var terms = normalize(input.value).split(" ");
      var count = 0;
      groups.forEach(function (group) {
        var category = group.querySelector("h2").textContent;
        var found = false;
        group.querySelectorAll("li").forEach(function (item) {
          var words = normalize([category, item.textContent, item.dataset.terms, item.querySelector("a").getAttribute("href")].join(" "));
          var match = terms.every(function (term) { return words.includes(term); });
          item.hidden = !match;
          if (match) { count++; found = true; }
        });
        group.hidden = !found;
      });
      search.querySelector("[role=status]").textContent = !input.value.trim() ? "" :
        count ? count + (count === 1 ? " result" : " results") : "No match. Try another word or call (780) 435-5300.";
    }
    input.addEventListener("input", filterServices);
    search.hidden = false;
    filterServices();
  }

  var welcome = document.querySelector("[data-welcome-popup]");
  function hideInvitation() {
    if (!welcome || welcome.hidden) return;
    var restore = welcome.contains(document.activeElement);
    welcome.hidden = true;
    document.body.classList.remove("invitation-open");
    if (restore) {
      var target = document.querySelector(".header-cta [data-appointment]");
      if (!target.getClientRects().length) target = document.querySelector(".header-phone");
      target.focus({preventScroll:true});
    }
  }
  if (welcome) {
    var seen = false;
    try { seen = sessionStorage.getItem("109-welcome-seen-v1") === "1"; } catch (_) {}
    if (!seen && !window.location.hash) {
      welcome.hidden = false;
      document.body.classList.add("invitation-open");
      try { sessionStorage.setItem("109-welcome-seen-v1", "1"); } catch (_) {}
      welcome.querySelector("[data-welcome-close]").addEventListener("click", hideInvitation);
      document.addEventListener("pointerdown", function (event) {
        if (!welcome.contains(event.target)) hideInvitation();
      });
      window.addEventListener("scroll", function () {
        if (window.scrollY > 100 && !welcome.contains(document.activeElement)) hideInvitation();
      }, {passive:true});
    }
  }

  // All booking shortcuts use the current page's form when available.
  document.querySelectorAll("[data-appointment]").forEach(function (link) {
    link.addEventListener("click", function (event) {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      hideInvitation();
      if (!form) return;
      event.preventDefault();
      if (!form.elements.reason.value) form.elements.reason.value = "appointment";
      form.scrollIntoView({behavior:"instant",block:"start"});
      form.elements.name.focus({preventScroll:true});
    });
  });
  if (form && window.location.hash === "#book" && !form.elements.reason.value) {
    form.elements.reason.value = "appointment";
  }

  if (form) {
    var button = form.querySelector("button[type='submit']");
    var status = form.querySelector("[data-form-status]");
    var busy = false;
    var ready = false;
    var finished = false;
    var endpoint = new URL(form.getAttribute("action"), document.baseURI);
    function report(message, error) {
      status.textContent = message;
      status.classList.toggle("form-error", !!error);
    }
    async function request(options) {
      var controller = new AbortController();
      var timeout = setTimeout(function () { controller.abort(); }, 20000);
      try {
        var response = await fetch(endpoint, Object.assign({credentials:"same-origin",cache:"no-store",headers:{"X-Enquiry-Request":"1"},signal:controller.signal}, options));
        var data = await response.json();
        return {response:response,data:data};
      } finally { clearTimeout(timeout); }
    }
    async function prepare() {
      try {
        if (window.location.protocol !== "https:" || endpoint.origin !== window.location.origin) throw new Error();
        var result = await request({method:"GET"});
        if (!result.response.ok || !result.data.csrf || !result.data.request_id) throw new Error();
        form.elements.csrf.value = result.data.csrf;
        form.elements.request_id.value = result.data.request_id;
        ready = true;
        button.disabled = false;
        report("", false);
      } catch (_) {
        report("The secure form is unavailable. Please call or email us using the details below.", true);
      }
    }
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      if (busy || finished || !ready || !form.reportValidity()) return;
      busy = true;
      button.disabled = true;
      button.textContent = "Sending…";
      form.setAttribute("aria-busy", "true");
      report("Sending your enquiry…", false);
      try {
        var result = await request({method:"POST",body:new URLSearchParams(new FormData(form))});
        if (!result.response.ok) {
          report((result.data.error || "We could not send your enquiry.") + " You can call or email us using the details below.", true);
          // Validation errors can be corrected. Delivery failures and ambiguous outcomes require office contact.
          finished = result.response.status !== 422;
        } else {
          finished = true;
          report(result.data.message, false);
          form.reset();
        }
      } catch (_) {
        finished = true;
        report("We could not confirm whether your enquiry was accepted. Please call or email us rather than submitting again.", true);
      } finally {
        busy = false;
        form.removeAttribute("aria-busy");
        button.disabled = finished;
        button.textContent = finished ? "Enquiry finished" : "Send enquiry";
      }
    });
    prepare();
  }
})();
