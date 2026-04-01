$(function() {
    console.log( "Document Ready from : Users Home." );
    
    initUsersDataTable();

});

const USERS_DATATABLE_LANGUAGE_OPTIONS = {
    "search": "",
    "searchPlaceholder": "Filtrer sur tous les champs",
    "infoEmpty": "Aucun utilisateur à afficher ",
    "infoFiltered": "",
    "zeroRecords" : "Aucun utilisateur correspondant trouvé",
    "info": "Affichage _START_ à _END_ sur _TOTAL_ utilisateurs (filtré sur _MAX_ utilisateurs au total)",
    "lengthMenu": "Afficher _MENU_ élements",
    "paginate": {
        "previous": " &#xef7d;",
        "next": "&#xe941;"
    }        
};

const initUsersDataTable = function(){
    const usersTableJQSelector = "#users_table";
    $(usersTableJQSelector).DataTable(getDatatableConfigWithExport(
        usersTableJQSelector,
        "export_utilisateurs",
        "Liste des Utilisateurs",
        USERS_DATATABLE_LANGUAGE_OPTIONS,
        disabledFilterColumns = ["actions"] // list of data-field_code attribute in <th> elements
    ));
};

console.log("Loaded : users_home.js");