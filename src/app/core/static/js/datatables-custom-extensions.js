// Merci ChatGPT...
$.extend($.fn.dataTableExt.oSort, {
    //---------------------------------------------------------------------
    //  Sorting of raw values based on the HTML attribute 'data-raw-value'
    // The attribute should be placed on the first child of a <td> element
    //--------------------------------------------------------------------
    "custom-raw-value-pre": function (a) {
        let rawValue = $(a).data('raw-value');
        if (typeof rawValue == "boolean" ){
            rawValue = rawValue ? 1 : 0; 
        }
        //console.log("Rawvalue = %o", rawValue);
        return rawValue;
    },

    "custom-raw-value-asc": function (a, b) {
        return a.localeCompare(b); // Tri alphabétique des données brutes
    },

    "custom-raw-value-desc": function (a, b) {
        return b.localeCompare(a);
    }
});

console.log("Loaded : datatables-custom-extensions.js");