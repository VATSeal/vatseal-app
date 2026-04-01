

function uuidv4() {
    return ([1e7]+-1e3+-4e3+-8e3+-1e11).replace(/[018]/g, c =>
      (c ^ crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> c / 4).toString(16)
    );
}

String.prototype.format = function() {
    let formatted = this;
    for (let i = 0; i < arguments.length; i++) {
        let regexp = new RegExp('\\{'+i+'\\}', 'gi');
        formatted = formatted.replace(regexp, arguments[i]);
    }
    return formatted;
};

String.prototype.escapeHTML = function() {
    var tagsToReplace = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;'
    };
    return this.replace(/[&<>]/g, function(tag) {
        return tagsToReplace[tag] || tag;
    });
};

String.prototype.addLineBreaksBeforeHTMLTags = function(tags) {
    const regex = new RegExp(`<(${tags.join('|')})`, 'g');
    return this.replace(regex, '\n<$1');
};

String.prototype.removeBackslashNLineBreaks = function() {
    return this.replace(/\n/g, '');
};


function isJSON(str) {
    try {
      JSON.parse(str);
    } catch (e) {
      return false;
    }
    return true;
}

function formatMonetaryValue(number, coef=1) {
    if (typeof number !== 'number') {
        return "Valeur non numérique";
    }

    const formatter = new Intl.NumberFormat('fr-FR', {
        style: 'currency',
        currency: 'EUR'
    });

    return formatter.format(number*coef);
}

function buildDatasetFromTable($table){
    var dataset = [];

    // Extraction des en-têtes de colonnes depuis les éléments th
    var headers = $table.find('[data-export-header-name]').map(function() {
        return $(this).data('export-header-name');
    }).get();

    // Ajout des en-têtes au dataset
    dataset.push(headers);

    // Extraction des données depuis les lignes de la table
    $table.find('tr').each(function() {
        var rowData = [];

        // Extraction des valeurs de cellules de données
        $(this).find('td [data-raw-value][data-include-in-export="true"]').each(function() {
        rowData.push($(this).data('raw-value'));
        });
        
        // Ajout des valeurs au dataset
        if (rowData.length > 0) {
        dataset.push(rowData);
        }
    });

    return dataset;
};

function standardKeysTests(event){

    if(event.key === "Backspace" 
    || event.key === "Tab"
    || event.key === "Home"
    || event.key === "End"
    || event.key === "Delete"
    || event.key === "ArrowUp"
    || event.key === "ArrowDown"
    || event.key === "ArrowLeft"
    || event.key === "ArrowRight"
    || (event.ctrlKey || event.metaKey) && event.key === "v"
    || (event.ctrlKey || event.metaKey) && event.key === "c"){
        return true;
    }else{
        return false;
    }
}

function eventKeyIsOnlyNumbers(event) {
    // Autoriser les touches de chiffres (0-9), Suppr, Backspace et Tab
    if (/[\d\s\t]/.test(event.key) 
    || standardKeysTests(event)
    ) {
        return true;
    } else {
        event.preventDefault();
        return false;
    }
};

function eventKeyIsOnlyNumbersAndDecimals(event) {
    // Autoriser les chiffres (0-9), Suppr, Backspace et Tab
    if (/[\d\s\t]/.test(event.key) 
        ||  standardKeysTests(event)
        ) {
        return true;
    }
    
    // Autoriser un seul point décimal et uniquement s'il n'y en a pas déjà un
    if (event.key === "." && !event.target.value.includes(".")) {
        return true;
    }

    // Empêcher toutes les autres touches et empêcher la saisie du caractère
    event.preventDefault();
    return false;
};

function setActiveMenu(menuLinkId, simulateClick=false){
    console.log("Activate %o", menuLinkId);
    // Remove all active classes on every menus
    // So this funtion can also be called afetr an ajax refresh and not only at page Load
    $(".menu_title").removeClass("active");

    // Targeting the desired menu to be active
    $menuLink = $("#" + menuLinkId);

    // Set menu active
    $menuLink.addClass("active");

    // Check if has parent menu to be deployed
    $potentialSubmenu = $menuLink.parent().parent();
    if($potentialSubmenu.hasClass("sub_menu")){
        // Deploy menu if needed
        // Simulate click on menu
        $link = $potentialSubmenu.parent().children("a:first-child");
        if(simulateClick){
            $link.trigger("click");
        }else{
            $potentialSubmenu.show();
            $link.addClass("open");
        }
    }

}

function getAllCheckboxGroupsCheckedValues(groupByHTMLAttr = 'data-field_code') {
    var allGroups = {};

    $('input[type="checkbox"][data-is_group="true"]').each(function() {
        var groupName = $(this).attr('data-field_code');
        var isChecked = $(this).is(':checked');

        if (groupName) {
            if (isChecked) {
                if (groupName in allGroups) {
                    allGroups[groupName].push($(this).val());
                } else {
                    allGroups[groupName] = [$(this).val()];
                }
            } else {
                if (!(groupName in allGroups)) {
                    allGroups[groupName] = [];
                }
            }
        }
    });

  return allGroups;
};

function getAllTextInputs(jQFilterParentSelector = '') {
    // TODO : Check data type attribute if float or int to correctly convert them if needed
    var textInputs = {};
    var jQSelector = jQFilterParentSelector+" input[type='text']";
    console.log("jQSelector : %o", jQSelector);
    $(jQSelector).each(function() {
        var fieldCode = $(this).attr('data-field_code');
        var value = $(this).val();
        if (fieldCode !== undefined && fieldCode !== null && fieldCode !== '') {
            textInputs[fieldCode] = value;
        }
    });
    return textInputs;
};

function getAllDateInputs() {
    // TODO : Check data type attribute if float or int to correctly convert them if needed
    var dateInputs = {};
    $('input[type="date"]').each(function() {
        var fieldCode = $(this).attr('data-field_code');
        var value = $(this).val();
        if (fieldCode !== undefined && fieldCode !== null && fieldCode !== '') {
            dateInputs[fieldCode] = value;
        }
    });
    return dateInputs;
};

const getTableSelectedCustomCheckBoxes = function(tableSelector){
    let selectedCustomCheckBoxes = [];
    $(tableSelector+" tr[data-editable='true'] td span.check[data-selected='true']").each(function(index){
        $checkspan  = $(this);
        selectedCustomCheckBoxes.push( $checkspan.data("raw-value"));
    });
    return selectedCustomCheckBoxes;
};

const getDateTag = function(withSeparator = true){
    const currentDate = new Date();

    const year = currentDate.getFullYear();
    const month = String(currentDate.getMonth() + 1).padStart(2, '0');
    const day = String(currentDate.getDate()).padStart(2, '0');
  
    const hours = String(currentDate.getHours()).padStart(2, '0');
    const minutes = String(currentDate.getMinutes()).padStart(2, '0');
    const seconds = String(currentDate.getSeconds()).padStart(2, '0');
  
    if (withSeparator) {
      return `${year}-${month}-${day}_${hours}h${minutes}.${seconds}`;
    } else {
      return `${year}${month}${day}_${hours}${minutes}${seconds}`;
    }
};

const getISODate = function(){
    const currentDate = new Date();

    const year = currentDate.getFullYear();
    const month = String(currentDate.getMonth() + 1).padStart(2, '0');
    const day = String(currentDate.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;

};

const toAdaptedDataSizeString = function(value, baseUnit = "B", outUnitLocale = "frFR", roundDecimals = 2) {
    // Remplacer les virgules par des points et enlever les espaces
    if (typeof value === 'string') {
        value = parseFloat(value.replace(/,/g, '.').replace(/\s+/g, ''));
    }

    // Localisation des suffixes d'unité
    const suffixLocale = {
        "B": outUnitLocale === "frFR" ? "o" : "B",
        "KB": outUnitLocale === "frFR" ? "Ko" : "KB",
        "MB": outUnitLocale === "frFR" ? "Mo" : "MB",
        "GB": outUnitLocale === "frFR" ? "Go" : "GB",
        "TB": outUnitLocale === "frFR" ? "To" : "TB"
    };

    // Définition des unités et index initial basé sur l'unité de base
    const units = ["B", "KB", "MB", "GB", "TB"];
    let unitIndex = units.indexOf(baseUnit);

    // Conversion de la valeur en Bytes si nécessaire
    value *= Math.pow(1024, unitIndex);

    // Réduction de la valeur aux unités plus grandes si nécessaire
    while (value >= 1000 && unitIndex < units.length - 1) {
        value /= 1024;
        unitIndex++;
    }

    // Formater la valeur avec le nombre de décimales souhaité et ajouter le suffixe localisé
    const formattedValue = `${value.toFixed(roundDecimals)} ${suffixLocale[units[unitIndex]]}`;

    return formattedValue;
};

const getMimeType = function(fileName) {
    const extension = fileName.slice(fileName.lastIndexOf('.')).toLowerCase();
    return MIME_TYPES[extension] || 'application/octet-stream';
};

const getDataTablesConfigInitCompleteSearchFieldsFunction = function(disabledColumns) {
    return function (settings, json) {
        this.api()
            .columns()
            .every(function (index) {
                var column = this;
                var field_code = column.header().getAttribute("data-field_code");
                if(field_code != null && !(disabledColumns.includes(field_code)) ){
                    var title = column.header().textContent;
                    // Créer un élément d'entrée et ajouter un écouteur d'événements
                    $('<br><input type="text" placeholder="Filtrer par '+title+'" class="col_filter" autocomplete="off"/>')
                        .appendTo($(column.header()))
                        .on('keyup change clear', function () {
                            if (column.search() !== this.value) {
                                column.search(this.value).draw();
                            }
                        }).on('click', function(e){
                            e.stopPropagation();
                        });
                }
            });
    };
  };
  
  const getDatatableConfigWithExport = function(tableTarget, exportFileSuffixName, exportFileTitle, languageOptions, disabledFilterColumns, orderColumnsConfig = [[0, "asc"]], pageLength = 10){
    const thElements = $(tableTarget).find("th");
    const targets = Array.from({ length: thElements.length }, (_, i) => i);
    //console.log("Targets = %o", targets);
    config = {
        "paging": true,
        "pageLength": pageLength,
        "searching" : true,
        "colReorder": true,
        "info": true,
        "lengthMenu": [[10, 25, 50,100,200,500, -1], [10, 25, 50,100,200,500, "tous les"]],
        "language": languageOptions,
        dom: 'lBfrtip',
        buttons: [
            {
                extend: 'excel', // Exportation
                text: 'Export Excel',
                exportOptions: {
                    modifier: {
                        search: 'applied', // Exportez uniquement les données filtrées
                        order: 'applied' // Exportez les données triées selon l'ordre actuel
                    },
                    format:{
                      body: function (data, row, column, node) {
                        // Récupérer l'attribut data-raw-value
                        return $(node).find('span').attr('data-raw-value') || data;
                      }
                    }
                },
                filename: function () {
                    let dateTag = getDateTag();
                    return `${dateTag}_${COMMON.APP_NAME.toLowerCase()}_${exportFileSuffixName}`; // Spécifiez le nom de fichier personnalisé ici
                },
                title : `Export `+COMMON.APP_NAME+` - ${exportFileTitle}`
            }
        ],
        columnDefs: [
            
            { type: 'custom-raw-value', targets: targets }
        ],
        "order": orderColumnsConfig,
        initComplete: getDataTablesConfigInitCompleteSearchFieldsFunction(disabledFilterColumns)
    };
    return config;
  };
  
  const getJSONFromHTMLDataAttributeValue= function(strJSONValue){
    let jsonStr = strJSONValue.replace(/'/g, '"');
    return JSON.parse(jsonStr);
  };
  
  const performStandardAjaxAction = function(actionData, sentData = null, callbackSuccess = null, callbackError = null){
    let action = getJSONFromHTMLDataAttributeValue(actionData);
      //console.log(action);
      let ajaxActionParams = {
        url: action.action_http_url, 
        dataType : "json",
        contentType: "application/json",
        method : action.action_http_verb,
        success: function(result){
          if(callbackSuccess){
            callbackSuccess(result);
          }else{
            flashMessage(result, "ok");
            setTimeout(function(){
                window.location.href = result.http_redirect_url;
            },1000);
          }
        },
        error:function(err){
            console.log("IN ERROR %o", err);
            if(callbackError){
              callbackError(err);
            }else{
              handleAPIError(err);
            }
        }
      };
      if(sentData!= null){
        ajaxActionParams["data"] = JSON.stringify(sentData);
      }
      $.ajax(ajaxActionParams);
  };

console.log("Loaded : common_functions.js");
  