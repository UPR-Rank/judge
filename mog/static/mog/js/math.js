// Carga MathJax (local) solo si algún texto .prose lleva fórmulas. Va después de convertir el Markdown.
(function () {
    'use strict';
    var mathjax = document.currentScript.dataset.mathjax;

    if (Array.from(document.querySelectorAll('.prose')).some(function (el) { return /\$|\\\(|\\\[|\\begin/.test(el.textContent); })) {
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
})();
