// Convierte Markdown con marked. Las fórmulas se apartan para que marked no las altere.
window.renderMarkdown = function (source) {
    'use strict';
    var math = [];
    var text = source.replace(
        /\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\\begin\{(\w+\*?)\}[\s\S]+?\\end\{\1\}|(?<!\\)\$[^$\n]+?\$/g,
        function (m) { return '@@M' + (math.push(m) - 1) + '@@'; }
    );
    return marked.parse(text).replace(/@@M(\d+)@@/g, function (_, i) {
        return math[i].replace(/&/g, '&amp;').replace(/</g, '&lt;');
    });
};
document.querySelectorAll('[data-markdown]').forEach(function (el) {
    'use strict';
    el.innerHTML = window.renderMarkdown(el.textContent);
    el.removeAttribute('data-markdown');
});
