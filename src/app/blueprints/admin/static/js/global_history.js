$(function() {
    console.log( "Global History page Document ready!" );
    /*--------------------------------------------
        EVENT MANAGERS ASSIGNMENT
    ----------------------------------------------*/ 

    // None ---
    
    /*--------------------------------------------
    Function lauched when apge is loaded
    ----------------------------------------------*/
    initGlobalHistoryDataTable();

});

const GLOBAL_HISTORY_DATATABLE_LANGUAGE_OPTIONS = {
    "search": "",
    "searchPlaceholder": "Filtrer sur tous les champs",
    "infoEmpty": "Aucune action à afficher ",
    "infoFiltered": "",
    "zeroRecords" : "Aucune action correspondante trouvée",
    "info": "Affichage _START_ à _END_ sur _TOTAL_ actions (filtré sur _MAX_ actions au total)",
    "lengthMenu": "Afficher _MENU_ élements",
    "paginate": {
        "previous": " &#xef7d;",
        "next": "&#xe941;"
    }        
};

const initGlobalHistoryDataTable = function(){
    const globalHistoryTableJQSelector = "#logs_table";
    $(globalHistoryTableJQSelector).DataTable(getDatatableConfigWithExport(
        globalHistoryTableJQSelector,
        "export_historique_actions",
        "Historique des action réalisées",
        GLOBAL_HISTORY_DATATABLE_LANGUAGE_OPTIONS,
        [],
        [[0, 'desc']]
    ));
};

console.log("Loaded : global_history.js");