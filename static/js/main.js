/* ==============================================
   FPO Online Intelligent — Main JavaScript v2.0
   ============================================== */

(function () {
  'use strict';

  /* ---- Theme Management ---- */
  const theme = localStorage.getItem('theme');
  if (theme === 'dark') {
    document.documentElement.classList.add('dark');
  } else {
    document.documentElement.classList.remove('dark');
  }

  /* ---- Scroll Reveal Animations ---- */
  function initScrollReveal() {
    const els = document.querySelectorAll('.reveal, .reveal-left, .reveal-right, .reveal-scale');
    if (!els.length) return;

    const observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    els.forEach(function (el) { observer.observe(el); });
  }

  /* ---- Navbar Scroll Effect ---- */
  function initNavbarScroll() {
    const nav = document.getElementById('main-navbar');
    if (!nav) return;
    let lastY = 0;
    window.addEventListener('scroll', function () {
      const y = window.scrollY;
      if (y > 60) {
        nav.classList.add('shadow-lg');
        nav.style.borderBottomColor = 'transparent';
      } else {
        nav.classList.remove('shadow-lg');
        nav.style.borderBottomColor = '';
      }
      lastY = y;
    }, { passive: true });
  }

  /* ---- Parallax Hero ---- */
  function initParallax() {
    const el = document.querySelector('.hero-parallax');
    if (!el) return;
    window.addEventListener('scroll', function () {
      var y = window.scrollY;
      if (y < 900) {
        el.style.transform = 'translateY(' + (y * 0.35) + 'px) scale(' + (1 + y * 0.0002) + ')';
      }
    }, { passive: true });
  }

  /* ---- Count-up Animation ---- */
  function initCountUp() {
    var els = document.querySelectorAll('[data-count]');
    if (!els.length) return;
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          var el = entry.target;
          var target = parseInt(el.getAttribute('data-count'), 10);
          var prefix = el.getAttribute('data-prefix') || '';
          var suffix = el.getAttribute('data-suffix') || '';
          var duration = 1800;
          var start = 0;
          var startTime = null;

          function animate(ts) {
            if (!startTime) startTime = ts;
            var progress = Math.min((ts - startTime) / duration, 1);
            var eased = 1 - Math.pow(1 - progress, 3);
            var current = Math.floor(eased * target);
            el.textContent = prefix + current + suffix;
            if (progress < 1) requestAnimationFrame(animate);
            else el.textContent = prefix + target + suffix;
          }
          requestAnimationFrame(animate);
          observer.unobserve(el);
        }
      });
    }, { threshold: 0.5 });
    els.forEach(function (el) { observer.observe(el); });
  }

  /* ---- Smooth anchor scrolling ---- */
  function initSmoothAnchors() {
    document.querySelectorAll('a[href^="#"]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        var target = document.querySelector(this.getAttribute('href'));
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  /* ---- Init All ---- */
  document.addEventListener('DOMContentLoaded', function () {
    initScrollReveal();
    initNavbarScroll();
    initParallax();
    initCountUp();
    initSmoothAnchors();
  });
})();
