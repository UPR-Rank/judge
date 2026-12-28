// Gráfico de rating del perfil. Los mismos datos están debajo en una tabla.
(function () {
    'use strict';
    var read = function (id) { return JSON.parse(document.getElementById(id).textContent); };
    var data = read('ratings');
    var divisions = read('divisions');
    var box = document.getElementById('rating-chart');
    var W = box.clientWidth, H = 240, L = 44, R = 16, T = 12, B = 28;
    var values = data.map(function (r) { return r.rating; });
    var min = Math.floor((Math.min.apply(null, values) - 50) / 100) * 100;
    var max = Math.ceil((Math.max.apply(null, values) + 50) / 100) * 100;
    var times = data.map(function (r) { return Date.parse(r.date); });
    var span = times[times.length - 1] - times[0];
    var x = function (i) { return span ? L + (W - L - R) * (times[i] - times[0]) / span : (L + W - R) / 2; };
    var y = function (v) { return T + (H - T - B) * (max - v) / (max - min); };
    var node = function (parent, tag, attrs, text) {
        var el = document.createElementNS('http://www.w3.org/2000/svg', tag);
        Object.keys(attrs).forEach(function (k) { el.setAttribute(k, attrs[k]); });
        if (text !== undefined) { el.textContent = text; }
        return parent.appendChild(el);
    };
    var svg = node(box, 'svg', { viewBox: '0 0 ' + W + ' ' + H, width: '100%', role: 'group', 'aria-label': 'Rating' });
    var step = Math.ceil((max - min) / 400) * 100;
    for (var v = min; v <= max; v += step) {
        node(svg, 'line', { x1: L, x2: W - R, y1: y(v), y2: y(v), 'class': 'grid' });
        node(svg, 'text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end' }, v);
    }
    divisions.forEach(function (d) {
        if (d.rating > min && d.rating < max) {
            node(svg, 'line', { x1: L, x2: W - R, y1: y(d.rating), y2: y(d.rating), stroke: d.color, 'stroke-width': 2 });
            node(svg, 'text', { x: W - R, y: y(d.rating) - 5, 'text-anchor': 'end' }, d.title);
        }
    });
    node(svg, 'text', { x: L, y: H - 6 }, data[0].date);
    if (span) { node(svg, 'text', { x: W - R, y: H - 6, 'text-anchor': 'end' }, data[data.length - 1].date); }
    node(svg, 'polyline', { points: data.map(function (r, i) { return x(i) + ',' + y(r.rating); }).join(' ') });
    data.forEach(function (r, i) {
        var label = r.name + ' · #' + r.rank + ' · ' + r.rating + ' (' + (r.change > 0 ? '+' : '') + r.change + ')';
        var a = node(svg, 'a', { href: r.url, 'aria-label': label });
        node(node(a, 'circle', { cx: x(i), cy: y(r.rating), r: 5 }), 'title', {}, label);
    });
})();
