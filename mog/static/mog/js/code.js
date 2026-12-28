// Código con CodeMirror fuera de la vista de problema. `data-readonly` lo deja solo para leer
// y `data-url` trae el texto de un archivo.
document.querySelectorAll('textarea[data-code]').forEach(function (area) {
    'use strict';
    var start = function () {
        var editor = CodeMirror.fromTextArea(area, {
            mode: area.dataset.code, theme: area.dataset.theme, readOnly: 'readonly' in area.dataset,
            lineNumbers: true, indentUnit: 4, matchBrackets: true, viewportMargin: Infinity,
            // Tab mueve el foco: así el teclado no queda atrapado.
            extraKeys: { Tab: false, 'Shift-Tab': false }
        });
        editor.getInputField().setAttribute('aria-label', area.getAttribute('aria-label'));
        document.fonts.ready.then(function () { editor.refresh(); });
    };
    if (!area.dataset.url) { start(); return; }
    fetch(area.dataset.url).then(function (r) { return r.text(); }).then(function (text) { area.value = text; start(); });
});
