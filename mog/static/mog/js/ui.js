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

    var clocks = document.querySelectorAll('[data-countdown]');
    if (clocks.length) {
        var end = Date.now() + 1000 * clocks[0].dataset.countdown;
        var timer = setInterval(function () {
            var s = Math.max(0, Math.round((end - Date.now()) / 1000));
            var text = [s / 3600, s % 3600 / 60, s % 60].map(function (n) {
                return String(Math.floor(n)).padStart(2, '0');
            }).join(':');
            clocks.forEach(function (clock) { clock.textContent = text; });
            if (!s) { clearInterval(timer); }
        }, 1000);
    }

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
})();
