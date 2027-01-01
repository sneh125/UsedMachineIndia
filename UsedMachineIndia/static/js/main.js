/* ==========================================================================
   UsedMachineIndia - Phase 1 Main JavaScript
   ========================================================================== */

document.addEventListener('DOMContentLoaded', function () {
  // 1. Navbar scroll shadow effect
  const navbar = document.querySelector('.umi-navbar');
  const backToTopBtn = document.getElementById('backToTopBtn');

  function handleScroll() {
    if (navbar) {
      if (window.scrollY > 24) {
        navbar.classList.add('navbar-scrolled');
      } else {
        navbar.classList.remove('navbar-scrolled');
      }
    }

    if (backToTopBtn) {
      if (window.scrollY > 320) {
        backToTopBtn.classList.add('show');
      } else {
        backToTopBtn.classList.remove('show');
      }
    }
  }

  window.addEventListener('scroll', handleScroll, { passive: true });
  handleScroll();

  if (backToTopBtn) {
    backToTopBtn.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  // 2. Dynamic Auth Coming-Soon Modal (Phase 2 placeholder)
  const authModal = document.getElementById('authComingSoonModal');
  if (authModal) {
    authModal.addEventListener('show.bs.modal', function (event) {
      const trigger = event.relatedTarget;
      const action = trigger ? trigger.getAttribute('data-auth-action') : 'Account';
      const titleEl = authModal.querySelector('.modal-title');
      const bodyEl = authModal.querySelector('#authModalMessage');

      if (titleEl) {
        titleEl.textContent = action + ' — Coming in Phase 2';
      }
      if (bodyEl) {
        bodyEl.textContent =
          'Buyer & Seller ' +
          action +
          ' functionality will be activated in Phase 2 (Authentication Module). Meanwhile, feel free to explore our platform or reach out via Contact Us.';
      }
    });
  }

  // 3. Client-side category filter for sample Featured Machinery cards
  const filterButtons = document.querySelectorAll('.umi-filter-btn');
  const machineItems = document.querySelectorAll('.umi-machine-item');

  if (filterButtons.length > 0 && machineItems.length > 0) {
    filterButtons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        const selectedCategory = btn.getAttribute('data-filter');

        filterButtons.forEach(function (b) {
          b.classList.remove('active');
        });
        btn.classList.add('active');

        machineItems.forEach(function (item) {
          const itemCategory = item.getAttribute('data-category');
          if (selectedCategory === 'all' || itemCategory === selectedCategory) {
            item.classList.remove('d-none');
          } else {
            item.classList.add('d-none');
          }
        });
      });
    });
  }

  // 4. Category card click jumps to Featured Machinery and activates filter
  const categoryCards = document.querySelectorAll('.umi-category-card[data-filter-target]');
  categoryCards.forEach(function (card) {
    card.addEventListener('click', function () {
      const targetFilter = card.getAttribute('data-filter-target');
      const featuredSection = document.getElementById('featured-machinery');
      const matchingBtn = document.querySelector('.umi-filter-btn[data-filter="' + targetFilter + '"]');

      if (matchingBtn) {
        matchingBtn.click();
      }
      if (featuredSection) {
        featuredSection.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });

  // 5. Auto-attach Show/Hide Eye Toggle to Password Inputs
  const passwordInputs = document.querySelectorAll('input[type="password"]');
  passwordInputs.forEach(function (input) {
    if (input.dataset.pwToggleAttached) {
      return;
    }
    input.dataset.pwToggleAttached = 'true';

    const wrapper = document.createElement('div');
    wrapper.className = 'input-group';
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);

    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = 'btn btn-outline-secondary umi-pw-toggle-btn';
    toggleBtn.setAttribute('aria-label', 'Toggle password visibility');
    toggleBtn.innerHTML = '<i class="bi bi-eye"></i>';

    toggleBtn.addEventListener('click', function () {
      const isPassword = input.getAttribute('type') === 'password';
      input.setAttribute('type', isPassword ? 'text' : 'password');
      toggleBtn.innerHTML = isPassword
        ? '<i class="bi bi-eye-slash"></i>'
        : '<i class="bi bi-eye"></i>';
    });

    wrapper.appendChild(toggleBtn);
  });

  // 6. Sync active highlight on machinery detail gallery thumbnails
  const carouselEl = document.getElementById('machineryImageCarousel');
  const thumbBtns = document.querySelectorAll('.umi-thumb-btn');
  if (carouselEl && thumbBtns.length > 0) {
    carouselEl.addEventListener('slid.bs.carousel', function (event) {
      thumbBtns.forEach(function (btn, idx) {
        if (idx === event.to) {
          btn.classList.add('active');
        } else {
          btn.classList.remove('active');
        }
      });
    });

    thumbBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        thumbBtns.forEach(function (b) {
          b.classList.remove('active');
        });
        btn.classList.add('active');
      });
    });
  }

  // 7. Smooth Scroll-Reveal for .umi-reveal sections
  const revealEls = document.querySelectorAll('.umi-reveal');
  if (revealEls.length > 0) {
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible');
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.08 }
      );
      revealEls.forEach(function (el) {
        observer.observe(el);
      });
    } else {
      revealEls.forEach(function (el) {
        el.classList.add('is-visible');
      });
    }
  }

  // 8. Pro Sign-in Orbital Rings Parallax & Hover Glow
  const proSignin = document.getElementById('umiProSignin');
  if (proSignin) {
    const proTrigger = proSignin.querySelector('[data-pro-signin-trigger]');
    if (proTrigger) {
      proTrigger.addEventListener('pointerenter', function () {
        proSignin.classList.add('is-hovering');
      });
      proTrigger.addEventListener('pointerleave', function () {
        proSignin.classList.remove('is-hovering');
      });
    }

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reducedMotion) {
      let frameId = null;
      let px = 0;
      let py = 0;
      let targetX = 0;
      let targetY = 0;

      window.addEventListener(
        'pointermove',
        function (event) {
          targetX = (event.clientX / window.innerWidth) * 2 - 1;
          targetY = (event.clientY / window.innerHeight) * 2 - 1;
        },
        { passive: true }
      );

      function animateOrbitalParallax() {
        px += (targetX - px) * 0.05;
        py += (targetY - py) * 0.05;
        proSignin.style.setProperty('--tx', (px * -14).toFixed(2) + 'px');
        proSignin.style.setProperty('--ty', (py * -10).toFixed(2) + 'px');
        frameId = window.requestAnimationFrame(animateOrbitalParallax);
      }

      frameId = window.requestAnimationFrame(animateOrbitalParallax);

      window.addEventListener('beforeunload', function () {
        if (frameId !== null) {
          window.cancelAnimationFrame(frameId);
        }
      });
    }
  }
});
