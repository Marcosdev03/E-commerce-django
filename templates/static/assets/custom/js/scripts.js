(function () {
    const selectVariacao = document.getElementById('select-variacoes');
    const preco = document.getElementById('variation-preco');
    const precoPromocional = document.getElementById('variation-preco-promocional');
    const precoOriginal = document.getElementById('variation-preco-original');
    const economia = document.querySelector('.detail-saving');
    const etiqueta = document.querySelector('.detail-sale-pill');

    if (!selectVariacao || !preco) return;

    selectVariacao.addEventListener('change', function () {
        const option = this.options[this.selectedIndex];
        const precoBase = Number(option.dataset.precoValor || 0);
        const precoPromo = Number(option.dataset.precoPromocionalValor || 0);
        const temDesconto = precoBase > 0 && precoPromo > 0 && precoPromo < precoBase;
        const percentual = temDesconto ? Math.round((precoBase - precoPromo) * 100 / precoBase) : 0;

        preco.textContent = option.dataset.preco || '';
        preco.hidden = temDesconto;
        if (precoOriginal) {
            precoOriginal.textContent = option.dataset.preco || '';
            precoOriginal.hidden = !temDesconto;
        }
        if (precoPromocional) {
            precoPromocional.textContent = option.dataset.precoPromocional || '';
            precoPromocional.hidden = !temDesconto;
        }
        if (economia) {
            economia.textContent = temDesconto ? 'Redução demonstrativa de ' + percentual + '%.' : '';
            economia.hidden = !temDesconto;
        }
        if (etiqueta) {
            etiqueta.textContent = percentual + '% DE ESTUDO';
            etiqueta.hidden = !temDesconto;
        }
    });
})();

(function () {
    const carousel = document.querySelector('[data-hero-carousel]');
    if (!carousel) return;

    const slides = Array.from(carousel.querySelectorAll('[data-hero-slide]'));
    const controls = Array.from(carousel.querySelectorAll('[data-hero-index]'));
    const previous = carousel.querySelector('[data-hero-prev]');
    const next = carousel.querySelector('[data-hero-next]');
    if (slides.length < 2 || controls.length !== slides.length) return;

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let activeIndex = 0;
    let timer = null;
    let pointerStart = null;
    let hovered = false;
    let focused = false;

    function showSlide(index) {
        activeIndex = (index + slides.length) % slides.length;
        slides.forEach(function (slide, position) {
            const active = position === activeIndex;
            slide.classList.toggle('is-active', active);
            slide.setAttribute('aria-hidden', String(!active));
        });
        controls.forEach(function (control, position) {
            const active = position === activeIndex;
            control.classList.toggle('is-active', active);
            control.setAttribute('aria-pressed', String(active));
        });
    }

    function stopRotation() {
        if (timer) window.clearInterval(timer);
        timer = null;
    }

    function startRotation() {
        stopRotation();
        if (!reducedMotion && !hovered && !focused) {
            timer = window.setInterval(function () {
                showSlide(activeIndex + 1);
            }, 6000);
        }
    }

    controls.forEach(function (control) {
        control.addEventListener('click', function () {
            showSlide(Number(control.dataset.heroIndex));
            startRotation();
        });
    });
    if (previous) {
        previous.addEventListener('click', function () {
            showSlide(activeIndex - 1);
            startRotation();
        });
    }
    if (next) {
        next.addEventListener('click', function () {
            showSlide(activeIndex + 1);
            startRotation();
        });
    }

    carousel.addEventListener('keydown', function (event) {
        if (event.key === 'ArrowRight') {
            event.preventDefault();
            showSlide(activeIndex + 1);
            startRotation();
        } else if (event.key === 'ArrowLeft') {
            event.preventDefault();
            showSlide(activeIndex - 1);
            startRotation();
        }
    });

    carousel.addEventListener('pointerdown', function (event) {
        pointerStart = event.clientX;
    });
    carousel.addEventListener('pointerup', function (event) {
        if (pointerStart === null) return;
        const distance = event.clientX - pointerStart;
        pointerStart = null;
        if (Math.abs(distance) < 45) return;
        showSlide(activeIndex + (distance < 0 ? 1 : -1));
        startRotation();
    });
    carousel.addEventListener('pointercancel', function () {
        pointerStart = null;
    });

    carousel.addEventListener('mouseenter', function () {
        hovered = true;
        stopRotation();
    });
    carousel.addEventListener('mouseleave', function () {
        hovered = false;
        startRotation();
    });
    carousel.addEventListener('focusin', function () {
        focused = true;
        stopRotation();
    });
    carousel.addEventListener('focusout', function (event) {
        if (!carousel.contains(event.relatedTarget)) {
            focused = false;
            startRotation();
        }
    });

    showSlide(0);
    startRotation();
})();

(function () {
    const rail = document.querySelector('[data-discovery-rail]');
    const button = document.querySelector('[data-discovery-next]');
    if (!rail || !button) return;

    button.addEventListener('click', function () {
        const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const atEnd = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2;
        if (atEnd) {
            rail.scrollTo({ left: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
            return;
        }
        rail.scrollBy({ left: 205, behavior: reduceMotion ? 'auto' : 'smooth' });
    });
})();
