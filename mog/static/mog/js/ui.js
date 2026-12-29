// Comportamiento común del rediseño: tema, diálogos, copiar, cuenta atrás y etiquetas.
(function () {
    'use strict';

    document.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
        button.addEventListener('click', function () {
            var root = document.documentElement;
            var theme = root.dataset.bsTheme === 'dark' ? 'light' : 'dark';
            root.dataset.bsTheme = theme;
            try { localStorage.setItem('theme', theme); } catch (e) { /* almacenamiento bloqueado */ }
        });
    });

    document.addEventListener('click', function (e) {
        var opener = e.target.closest('[data-dialog]');
        if (opener) {
            document.getElementById(opener.dataset.dialog).showModal();
        }
        var copy = e.target.closest('[data-copy]');
        if (copy) {
            copyText(copy.parentNode.nextElementSibling.textContent).then(function () {
                copy.querySelector('use').setAttribute('href', '#i-check');
                setTimeout(function () { copy.querySelector('use').setAttribute('href', '#i-copy'); }, 2000);
            });
        }
    });

    // navigator.clipboard solo existe con HTTPS o en localhost.
    function copyText(text) {
        if (navigator.clipboard) {
            return navigator.clipboard.writeText(text);
        }
        var area = document.createElement('textarea');
        area.value = text;
        document.body.appendChild(area);
        area.select();
        document.execCommand('copy');
        area.remove();
        return Promise.resolve();
    }

    document.querySelectorAll('[data-countdown]').forEach(function (clock) {
        var end = Date.now() + 1000 * clock.dataset.countdown;
        var tick = function () {
            var s = Math.max(0, Math.round((end - Date.now()) / 1000));
            var days = Math.floor(s / 86400);
            clock.textContent = (days ? days + ' d ' : '') + [s % 86400 / 3600, s % 3600 / 60, s % 60].map(function (n) {
                return String(Math.floor(n)).padStart(2, '0');
            }).join(':');
            if (!s) {
                clearInterval(timer);
                if (clock.dataset.then === 'reload') { location.reload(); }
            }
        };
        var timer = setInterval(tick, 1000);
        tick();
    });

    // En móvil la pestaña abierta puede quedar fuera de la vista.
    var tab = document.querySelector('.tabs [aria-current]');
    if (tab) { tab.parentNode.scrollLeft = tab.offsetLeft - 16; }

    document.addEventListener('submit', function (e) {
        var form = e.target;
        if (form.dataset.confirm && !confirm(form.dataset.confirm)) { e.preventDefault(); return; }
        // Las importaciones tardan: se avisa y se evita el doble envío.
        if (form.dataset.wait) {
            e.submitter.disabled = true;
            e.submitter.textContent = form.dataset.wait;
        }
    });

    document.addEventListener('change', function (e) {
        if ('autosubmit' in e.target.dataset) { e.target.form.requestSubmit(); }
    });

    var topics = document.getElementById('topics');
    if (topics) {
        var list = topics.querySelector('ul');
        var toggle = topics.querySelector('button');
        var open = function (value) {
            topics.classList.toggle('open', value);
            toggle.setAttribute('aria-expanded', value);
        };
        toggle.hidden = list.scrollHeight <= list.clientHeight + 4;
        toggle.addEventListener('click', function () { open(!topics.classList.contains('open')); });
        // Con el teclado se puede llegar a una etiqueta que estaba oculta.
        list.addEventListener('focusin', function (e) {
            if (e.target.offsetTop - list.offsetTop > list.clientHeight) { open(true); }
        });
    }

    /* Mientras el juez trabaja, se vuelve a pedir la página cada vez más despacio. */
    var delay = 3000;
    var poll = function () {
        if (!document.querySelector('[data-pending]')) { return; }
        setTimeout(function () {
            fetch(location.pathname + location.search).then(function (response) {
                if (!response.ok) { throw new Error(response.status); }
                return response.text();
            }).then(function (html) {
                var page = new DOMParser().parseFromString(html, 'text/html');
                document.querySelectorAll('[data-live]').forEach(function (el) {
                    var fresh = page.querySelector('[data-live="' + el.dataset.live + '"]');
                    if (fresh && fresh.innerHTML !== el.innerHTML) { el.innerHTML = fresh.innerHTML; }
                });
            }).catch(function () { /* sin red: se reintenta */ }).then(poll);
        }, delay);
        delay = Math.min(delay * 1.5, 30000);
    };
    poll();
})();
