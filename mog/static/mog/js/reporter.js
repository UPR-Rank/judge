// Opens/closes the feedback <dialog> rendered by mog/includes/_reporter.html.
(function () {
    'use strict';
    var dialog = document.getElementById('reporter');
    if (!dialog) {
        return;
    }
    document.querySelector('#report-issues .reporter-button').addEventListener('click', function (e) {
        e.preventDefault();
        dialog.showModal();
    });
    dialog.querySelectorAll('[data-reporter-close]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            dialog.close();
        });
    });
    // Click on the backdrop closes it, like the Bootstrap modal did.
    dialog.addEventListener('click', function (e) {
        if (e.target === dialog) {
            dialog.close();
        }
    });
})();
