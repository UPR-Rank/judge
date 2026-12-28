// Editores de los formularios. El <textarea> es siempre el campo que se envía.
(function () {
    'use strict';
    var tools = function (id, area) {
        var bar = document.getElementById(id).content.firstElementChild.cloneNode(true);
        area.before(bar);
        return bar;
    };

    document.querySelectorAll('textarea.summernote-editor').forEach(function (area) {
        var bar = tools('rich-tools', area);
        var view = document.createElement('div');
        var label = document.querySelector('label[for="' + area.id + '"]');
        view.className = 'prose ed-view tex2jax_ignore';
        view.contentEditable = 'true';
        view.setAttribute('role', 'textbox');
        view.setAttribute('aria-multiline', 'true');
        view.setAttribute('aria-label', label.textContent);
        if (area.getAttribute('aria-invalid')) { view.setAttribute('aria-invalid', 'true'); }
        view.innerHTML = area.value;
        area.after(view);
        area.hidden = true;
        // Un campo oculto y obligatorio bloquearía el envío sin decir por qué; lo valida el servidor.
        area.required = false;
        label.addEventListener('click', function () { (area.hidden ? view : area).focus(); });

        // Solo se copia lo que se toca: abrir y guardar no reescribe el HTML original.
        var save = function () { area.value = view.textContent.trim() || view.querySelector('img, table, hr') ? view.innerHTML : ''; };
        view.addEventListener('input', save);

        // execCommand está obsoleto, pero todos los navegadores lo mantienen y evita una biblioteca.
        var run = function (cmd, arg) {
            view.focus();
            document.execCommand(cmd, false, arg);
            save();
        };
        // Sin esto el botón se lleva el foco y se pierde la selección.
        bar.addEventListener('mousedown', function (e) { e.preventDefault(); });
        bar.addEventListener('click', function (e) {
            var button = e.target.closest('button');
            if (!button) { return; }
            if ('source' in button.dataset) {
                var source = area.hidden;
                if (!source) { view.innerHTML = area.value; }
                area.hidden = !source;
                view.hidden = source;
                button.setAttribute('aria-pressed', source);
                bar.querySelectorAll('button:not([data-source])').forEach(function (b) { b.disabled = source; });
            } else if ('image' in button.dataset) {
                var file = document.createElement('input');
                file.type = 'file';
                file.accept = 'image/*';
                file.addEventListener('change', function () {
                    var reader = new FileReader();
                    reader.addEventListener('load', function () { run('insertImage', reader.result); });
                    reader.readAsDataURL(file.files[0]);
                });
                file.click();
            } else if (button.dataset.ask) {
                var range = getSelection().rangeCount && getSelection().getRangeAt(0);
                var url = prompt(button.dataset.ask, 'https://');
                if (url) {
                    if (range) { getSelection().removeAllRanges(); getSelection().addRange(range); }
                    run(button.dataset.cmd, url);
                }
            } else {
                run(button.dataset.cmd, button.dataset.arg);
            }
        });
    });

    document.querySelectorAll('textarea.markdown-editor').forEach(function (area) {
        var view = document.createElement('div');
        view.className = 'prose ed-view';
        view.hidden = true;
        area.after(view);
        tools('markdown-tools', area).querySelector('[data-preview]').addEventListener('click', function () {
            var preview = view.hidden;
            if (preview) {
                view.innerHTML = window.renderMarkdown(area.value);
                window.renderMath(view);
            }
            view.hidden = !preview;
            area.hidden = preview;
            this.setAttribute('aria-pressed', preview);
        });
        // Un obligatorio vacío con la vista previa abierta no se podría señalar.
        area.addEventListener('invalid', function () { view.hidden = true; area.hidden = false; });
    });

    // El color se puede escribir o elegir; un <input type="color"> solo no admite vacío.
    var balloon = document.getElementById('id_balloon');
    if (balloon) {
        var picker = document.createElement('input');
        picker.type = 'color';
        picker.setAttribute('aria-label', document.querySelector('label[for="id_balloon"]').textContent);
        if (/^#[0-9a-f]{6}$/i.test(balloon.value)) { picker.value = balloon.value; }
        picker.addEventListener('input', function () { balloon.value = picker.value; });
        balloon.after(picker);
    }
})();
