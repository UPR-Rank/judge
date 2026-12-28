// Vista de problema: enunciado, paneles, editor, borrador y seguimiento del veredicto.
(function () {
    'use strict';
    var mathjax = document.currentScript.dataset.mathjax;
    var ws = document.querySelector('.ws');
    var wide = matchMedia('(min-width: 992px)');

    /* Enunciado en Markdown. Las fórmulas se apartan para que marked no las altere. */
    document.querySelectorAll('[data-markdown]').forEach(function (el) {
        var math = [];
        var text = el.textContent.replace(
            /\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\\begin\{(\w+\*?)\}[\s\S]+?\\end\{\1\}|(?<!\\)\$[^$\n]+?\$/g,
            function (m) { return '@@M' + (math.push(m) - 1) + '@@'; }
        );
        el.innerHTML = marked.parse(text).replace(/@@M(\d+)@@/g, function (_, i) {
            return math[i].replace(/&/g, '&amp;').replace(/</g, '&lt;');
        });
        el.removeAttribute('data-markdown');
    });

    if (/\$|\\\(|\\\[|\\begin/.test(document.getElementById('description').textContent)) {
        window.MathJax = {
            jax: ['input/TeX', 'output/SVG'],
            extensions: ['tex2jax.js', 'TeX/AMSmath.js', 'TeX/AMSsymbols.js'],
            tex2jax: {
                inlineMath: [['$', '$'], ['\\(', '\\)']],
                displayMath: [['$$', '$$'], ['\\[', '\\]']],
                processEscapes: true
            },
            messageStyle: 'none',
            showMathMenu: false,
            menuSettings: { inTabOrder: false }
        };
        var script = document.createElement('script');
        script.src = mathjax;
        document.head.appendChild(script);
    }

    /* Divisores: ratón, táctil y flechas; el tamaño se recuerda. */
    document.querySelectorAll('[data-split]').forEach(function (split) {
        var name = split.dataset.split;
        var min = +split.getAttribute('aria-valuemin');
        var max = +split.getAttribute('aria-valuemax');
        var set = function (value) {
            value = Math.round(Math.min(max, Math.max(min, value)));
            ws.style.setProperty(name, value);
            split.setAttribute('aria-valuenow', value);
            try { localStorage.setItem('split' + name, value); } catch (e) { /* almacenamiento bloqueado */ }
        };
        try { if (localStorage.getItem('split' + name)) { set(+localStorage.getItem('split' + name)); } } catch (e) { /* ídem */ }
        split.addEventListener('pointerdown', function (e) {
            split.setPointerCapture(e.pointerId);
            split.classList.add('dragging');
            e.preventDefault();
        });
        split.addEventListener('pointermove', function (e) {
            if (!split.classList.contains('dragging')) { return; }
            var box = split.parentNode.getBoundingClientRect();
            set(name === '--left' ? 100 * (e.clientX - box.left) / box.width : 100 * (e.clientY - box.top) / box.height);
        });
        ['pointerup', 'pointercancel'].forEach(function (type) {
            split.addEventListener(type, function () { split.classList.remove('dragging'); });
        });
        split.addEventListener('keydown', function (e) {
            var step = { ArrowLeft: -2, ArrowUp: -2, ArrowRight: 2, ArrowDown: 2 }[e.key];
            if (step) {
                set(+split.getAttribute('aria-valuenow') + step);
                e.preventDefault();
            }
        });
    });

    /* Editor. */
    var form = document.getElementById('submit-form');
    var source = document.getElementById('source');
    var compiler = document.getElementById('compiler');
    var draftState = document.getElementById('draft-state');
    var cursor = document.getElementById('cursor');
    var submit = document.querySelector('button[form="submit-form"]');

    var editor = CodeMirror.fromTextArea(source, {
        lineNumbers: true, indentUnit: 4, theme: source.dataset.theme,
        matchBrackets: true, autoCloseBrackets: true, styleActiveLine: true
    });
    editor.getInputField().setAttribute('aria-label', source.getAttribute('aria-label'));

    var tabKeys = {
        Tab: function (cm) {
            if (cm.somethingSelected()) { cm.indentSelection('add'); } else { cm.execCommand('insertSoftTab'); }
        },
        'Shift-Tab': 'indentLess',
        // Tras Esc, Tab vuelve a mover el foco: si no, el teclado queda atrapado.
        Esc: function (cm) { cm.setOption('extraKeys', { Tab: false, 'Shift-Tab': false }); }
    };
    editor.setOption('extraKeys', tabKeys);
    editor.on('blur', function () { editor.setOption('extraKeys', tabKeys); });

    // sessionStorage y no localStorage: en un laboratorio el siguiente alumno no debe ver el código.
    var draftKey = function () { return source.dataset.draft + compiler.value; };
    var loadDraft = function () {
        var draft = null;
        try { draft = sessionStorage.getItem(draftKey()); } catch (e) { /* almacenamiento bloqueado */ }
        if (draft !== null) { editor.setValue(draft); }
    };
    var setMode = function () {
        editor.setOption('mode', compiler.selectedOptions.length ? compiler.selectedOptions[0].dataset.mime : null);
    };
    editor.on('change', function () {
        try {
            sessionStorage.setItem(draftKey(), editor.getValue());
            draftState.textContent = draftState.dataset.saved;
        } catch (e) { draftState.textContent = ''; }
    });
    editor.on('cursorActivity', function () {
        var at = editor.getCursor();
        cursor.textContent = cursor.dataset.label.replace('%l', at.line + 1).replace('%c', at.ch + 1);
    });
    compiler.addEventListener('change', function () { setMode(); loadDraft(); });
    setMode();
    loadDraft();
    editor.clearHistory();

    document.getElementById('source-file').addEventListener('change', function () {
        var input = this;
        if (input.files.length) {
            input.files[0].text().then(function (text) {
                editor.setValue(text);
                input.value = '';
                editor.focus();
            });
        }
    });

    if (submit) {
        form.addEventListener('submit', function () { submit.disabled = true; });
        // Al volver con «Atrás» la página puede venir de la caché con el botón apagado.
        addEventListener('pageshow', function () { submit.disabled = false; });
        document.addEventListener('keydown', function (e) {
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !submit.disabled) {
                e.preventDefault();
                form.requestSubmit(submit);
            }
        });
    }

    /* Pestañas: la activa va en la URL. En pantalla ancha el editor siempre está a la vista. */
    var show = function (id) { bootstrap.Tab.getOrCreateInstance(document.getElementById('t-' + id)).show(); };
    document.querySelectorAll('.ws-left [role="tab"]').forEach(function (tab) {
        tab.addEventListener('shown.bs.tab', function () {
            history.replaceState(null, '', tab.dataset.bsTarget);
            editor.refresh();
        });
    });
    wide.addEventListener('change', function () {
        if (wide.matches && document.getElementById('code').classList.contains('active')) { show('description'); }
        editor.refresh();
    });
    if (location.hash === '#submissions') {
        show('submissions');
        show('result');
    } else if (!wide.matches && (location.hash === '#code' || ws.dataset.view === 'code')) {
        show('code');
    }
    document.fonts.ready.then(function () { editor.refresh(); });

    /* Mientras el juez trabaja, se vuelve a pedir la página cada vez más despacio. */
    var delay = 3000;
    var poll = function () {
        if (!document.querySelector('[data-pending]')) { return; }
        setTimeout(function () {
            fetch(location.pathname).then(function (response) {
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
