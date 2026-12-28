// Carga MathJax (local) solo si algún texto .prose lleva fórmulas. Va después de convertir el Markdown.
// `renderMath` repite el proceso con texto nuevo, como la vista previa del editor.
(function () {
    'use strict';
    var mathjax = document.currentScript.dataset.mathjax;

    window.renderMath = function (el) {
        if (!/\$|\\\(|\\\[|\\begin/.test(el.textContent)) { return; }
        if (window.MathJax) {
            // Aún sin cargar no hace falta nada: al llegar recorre toda la página.
            if (window.MathJax.Hub) { window.MathJax.Hub.Queue(['Typeset', window.MathJax.Hub, el]); }
            return;
        }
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
    };
    document.querySelectorAll('.prose:not([contenteditable])').forEach(window.renderMath);
})();
