odoo.define('l10n_mx_openeducat_evaluation.custom_grade_focus', function (require) {
    "use strict";

    var ListRenderer = require('web.ListRenderer');

    ListRenderer.include({
        _onKeydown: function (event) {
            this._super.apply(this, arguments);
            if (event.key === "Enter") {
                event.preventDefault();

                var $currentInput = $(event.target);
                var $currentRow = $currentInput.closest("tr");
                $currentRow.addClass('evaluated-row'); // Agrega clase de color

                var $inputs = this.$el.find('td.o_list_cell_editable input');
                var currentIndex = $inputs.index($currentInput);
                var $nextInput = $inputs.eq(currentIndex + 1);

                if ($nextInput.length) {
                    $nextInput.focus();
                }
            }
        }
    });
});
