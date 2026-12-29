// Inscripciones de un concurso: selección múltiple y datos que llegan aparte (accesos, grupos, instituciones).
(function () {
    'use strict';
    var table = document.getElementById('instances');
    if (!table) { return; }
    var json = function (url) { return fetch(url).then(function (r) { return r.json(); }).then(function (r) { return r.data; }); };
    var boxes = Array.from(table.querySelectorAll('tbody input[type="checkbox"]'));
    var bulk = document.getElementById('bulk');

    var update = function () {
        var ids = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.value; });
        bulk.querySelector('[data-count]').textContent = ids.length;
        bulk.querySelectorAll('button').forEach(function (b) { b.disabled = !ids.length; });
        document.querySelectorAll('input[name^="instances-"][name$="-selected"]').forEach(function (field) { field.value = ids.join(','); });
    };
    table.addEventListener('change', function (e) {
        if ('all' in e.target.dataset) { boxes.forEach(function (b) { b.checked = e.target.checked; }); }
        update();
    });
    // Al volver atrás el navegador puede conservar las casillas marcadas.
    window.addEventListener('pageshow', update);

    json(table.dataset.info).then(function (data) {
        table.querySelectorAll('[data-instance]').forEach(function (cell) {
            var item = data[cell.dataset.instance];
            var who = item.team || item.user;
            (item.team ? item.team.profiles : []).forEach(function (profile) {
                var link = document.createElement('a');
                link.className = 'user';
                link.href = '/user/' + profile.id;
                link.textContent = profile.username;
                cell.append(link, ' · ');
            });
            cell.append(who.last_login ? table.dataset.login + ': ' + who.last_login : table.dataset.never);
        });
    });
    // El modelo se llena una vez y sirve para todos los campos de grupo.
    json(table.dataset.groups).then(function (names) {
        names.filter(Boolean).forEach(function (name) { document.getElementById('groups').append(new Option(name, name)); });
    });
    json(table.dataset.institutions).then(function (items) {
        document.querySelectorAll('select[data-institutions]').forEach(function (select) {
            items.forEach(function (item) {
                if (String(item.id) !== select.options[0].value) { select.append(new Option(item.name, item.id)); }
            });
        });
    });
})();
