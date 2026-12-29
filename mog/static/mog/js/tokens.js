// Autocompletado de usuarios y equipos. Un <input data-tokens="url"> guarda los id separados por comas,
// que es lo que esperan las vistas. `data-fixed` es el nombre del primer id, que no se puede quitar.
(function () {
    'use strict';
    var texts = document.currentScript.dataset;

    document.querySelectorAll('input[data-tokens]').forEach(function (field) {
        var chosen = [];
        var box = document.createElement('div');
        var search = document.createElement('input');
        var list = document.createElement('ul');
        var status = document.createElement('span');
        var active = -1, timer, last = 0;

        box.className = 'tokens';
        list.id = field.id + '-list';
        list.setAttribute('role', 'listbox');
        list.hidden = true;
        status.className = 'visually-hidden';
        status.setAttribute('role', 'status');
        search.type = 'text';
        search.autocomplete = 'off';
        [['role', 'combobox'], ['aria-autocomplete', 'list'], ['aria-expanded', 'false'], ['aria-controls', list.id]].forEach(function (a) {
            search.setAttribute(a[0], a[1]);
        });
        field.type = 'hidden';
        field.after(box);
        box.append(search, list, status);
        // La etiqueta apuntaba al campo original, ahora oculto.
        search.id = field.id + '-search';
        document.querySelector('label[for="' + field.id + '"]').htmlFor = search.id;

        var save = function () { field.value = chosen.join(','); };
        var close = function () {
            list.hidden = true;
            active = -1;
            search.setAttribute('aria-expanded', 'false');
            search.removeAttribute('aria-activedescendant');
        };
        var add = function (id, name, fixed) {
            var chip = document.createElement('span');
            chip.className = 'chip';
            chip.textContent = name;
            chosen.push(String(id));
            if (!fixed) {
                var remove = document.createElement('button');
                remove.type = 'button';
                remove.textContent = '×';
                remove.setAttribute('aria-label', texts.remove + ' ' + name);
                remove.addEventListener('click', function () {
                    chosen.splice(chosen.indexOf(String(id)), 1);
                    chip.remove();
                    save();
                    search.focus();
                });
                chip.append(' ', remove);
            }
            box.insertBefore(chip, search);
            save();
        };
        var mark = function (index) {
            var options = list.querySelectorAll('[role="option"]');
            if (!options.length) { return; }
            active = (index + options.length) % options.length;
            options.forEach(function (o, i) { o.setAttribute('aria-selected', i === active); });
            options[active].scrollIntoView({ block: 'nearest' });
            search.setAttribute('aria-activedescendant', options[active].id);
        };
        var show = function (items) {
            list.textContent = '';
            items.filter(function (item) { return chosen.indexOf(String(item.id)) < 0; }).forEach(function (item, i) {
                var name = item.username || item.name;
                var option = document.createElement('li');
                var detail = document.createElement('small');
                option.id = list.id + '-' + i;
                option.setAttribute('role', 'option');
                option.textContent = name;
                detail.textContent = [item.first_name, item.last_name, item.description, item.institution].filter(Boolean).join(' ');
                option.append(detail);
                // mousedown, porque click llega después de perder el foco.
                option.addEventListener('mousedown', function (e) {
                    e.preventDefault();
                    add(item.id, name);
                    search.value = '';
                    close();
                });
                list.append(option);
            });
            status.textContent = list.children.length ? '' : texts.empty;
            if (!list.children.length) {
                var none = document.createElement('li');
                none.textContent = texts.empty;
                list.append(none);
            }
            list.hidden = false;
            search.setAttribute('aria-expanded', 'true');
            mark(0);
        };

        search.addEventListener('input', function () {
            clearTimeout(timer);
            var turn = ++last;
            if (!search.value.trim()) { close(); return; }
            timer = setTimeout(function () {
                fetch(field.dataset.tokens + '?q=' + encodeURIComponent(search.value.trim()))
                    .then(function (response) { return response.json(); })
                    // Una respuesta vieja no debe pisar a la nueva.
                    .then(function (items) { if (turn === last) { show(items); } })
                    .catch(close);
            }, 200);
        });
        search.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') {
                // Enter elige; nunca envía el formulario a medio escribir.
                e.preventDefault();
                if (active >= 0) { list.children[active].dispatchEvent(new MouseEvent('mousedown', { cancelable: true })); }
            } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
                e.preventDefault();
                if (!list.hidden) { mark(active + (e.key === 'ArrowDown' ? 1 : -1)); }
            } else if (e.key === 'Escape' && !list.hidden) {
                e.preventDefault();
                close();
            } else if (e.key === 'Backspace' && !search.value) {
                var buttons = box.querySelectorAll('.chip button');
                if (buttons.length) { buttons[buttons.length - 1].click(); }
            }
        });
        search.addEventListener('blur', function () { last++; close(); });
        if (field.dataset.fixed) { add(field.value, field.dataset.fixed, true); }
    });
})();
