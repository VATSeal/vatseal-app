$(document).ready(function() {
    // Sélectionnez l'image par son ID
    var img = document.getElementById('profilePic');
    
    // Vérifiez si l'image est chargée correctement
    if(img){
        img.onerror = function() {
            // Si l'image ne se charge pas, ajoutez la classe pour afficher l'icône par défaut
            img.classList.add('default_icon');
        };
    }

});

$(function() {
    console.log( "Document Ready from common_ui_hanlders.js" );

    /*-------------------------------------------------
    ASSIGNATION DES GESTIONNAIRES D'EVENEMENTS COMMUNS
    --------------------------------------------------*/ 

    $(document).on("click", "table.table-with-selectable-full-lines tbody tr[data-editable='true']", function(e){ handleClickOnSelectableFullLine(e, $(this)); });
    $(document).on("click", ".menu_title.with_submenus", function(e){ handleMenuWithSubmenuClick(e, $(this)); });
    $(document).on("click", ".copy_to_clipboard", function(e){ handleCopyToClipboardClick(e, $(this)); });
    $(document).on("click", ".copy_to_clipboard_link", function(e){ handleCopyToClipboardLinkClick(e, $(this)); });

    
    // ELements scroll triggers
    $(document).on("click", ".scroll_trigger", function(e){ handleScrollTriggerTarget(e, $(this)); });

    // Tooltip events handlers
    $(document).on('mouseenter', '.help-icon', function(e) { handleHelpIconMouseEnter(e, $(this)); });
    $(document).on('mouseleave', '.help-icon', function(e) { handleHelpIconMouseLeave(e, $(this)); });
    $(document).on('mouseenter', '.tooltip', function(e) { handleTooltipMouseEnter(e, $(this)); });
    $(document).on('mouseleave', '.tooltip', function(e) { handleTooltipMouseLeave(e, $(this)); });
    $(document).on('htmx:afterOnLoad', ".help-icon", function(e) { handleTooltipHTMXAfterLoad(e, $(this)); });
        
});

var handleMenuWithSubmenuClick = function(e, $menuTitle){
    menuTitleId = $menuTitle.attr("id");
    console.log("Clicked on %s", menuTitleId);
    // Close other opened menus
    $(".menu_title.with_submenus.open").not("#" + menuTitleId).toggleClass("open")
    .parent().find(".sub_menu").slideToggle(150);
    // Open the selected menu
    $menuTitle.toggleClass("open");
    $menuTitle.parent().find(".sub_menu").slideToggle(150);

};

var handleClickOnSelectableFullLine = function(e, $line){
    e.stopPropagation();
    //console.log("Clicked on line ! %o", $line);
    $checkspan  = $line.find(".check");
    currentVal = $checkspan.data("selected");
    newVal = !currentVal;
    $checkspan.toggleClass("icon-check")
        .toggleClass("icon-check-empty")
        .data("selected", newVal)
        .attr("data-selected", newVal);
};

var hasInputsChanged = function(scope){
    $inputs = $(scope);
    var hasChanged = false;
    // check for each inputs if data-original_value is different from value
    $inputs.each(function(index){
        $input = $(this);
        //console.log($input, $input.attr("type"));
        let inputType = $input.attr("type");
        if(inputType === undefined)
        {
            inputType = $input.attr("data-custom_type")
        }
        switch(inputType){
            case "text":
            case "password":
            case "date":
                {
                var initialValue = $input[0].defaultValue;
                var value = $input.val();
                if(value != initialValue){
                    hasChanged =  true;
                }
                
                break;
            }
            case "checkbox":{
                var initialValue = $input.data("initial_checked_value");
                var value = $input.is(":checked") ? "checked" : "";
                if(value != initialValue){
                    hasChanged =  true;
                }
                break;
            }
            case "custom_checkbox":{
                var initialValue = $input.data("initial_selected");
                var value = $input.data("selected");
                if(value != initialValue){
                    hasChanged =  true;
                }
                break;
            }
            case "select":{
                var initialValue = $input.data("initial_value");
                var value = $input.val();
                if(value != initialValue){
                    hasChanged =  true;
                }
                break;
            }
            default:{
                console.error("hasInputsChanged type %s not handled !", inputType);
                break;
            }
        }
    });
    return hasChanged;
};

var handleCopyToClipboardClick = function(e, $copyElement){
    // Empêcher le comportement par défaut du lien
    e.preventDefault();
            
    // Récupérer la valeur de l'attribut data-uri
    var textToCopy = $copyElement.data('text_to_copy');
    let message = $copyElement.data('copy_popup_message'); 
    // Copier la valeur dans le presse-papiers
    navigator.clipboard.writeText(textToCopy).then(function() {

        aboveElementTextPopup($copyElement, message);
        console.log('Texte copié avec succès : ' + textToCopy);
    }, function(err) {
        console.error('Erreur lors de la copie : ', err);
    });

};

var handleCopyToClipboardLinkClick = function(e, $link){
    // Empêcher le comportement par défaut du lien
    e.preventDefault();
            
    // Récupérer la valeur de l'attribut data-uri
    var uri = $link.data('uri');

    // Copier la valeur dans le presse-papiers
    navigator.clipboard.writeText(uri).then(function() {

        aboveElementTextPopup($link, "Lien copié");
        console.log('Texte copié avec succès : ' + uri);
    }, function(err) {
        console.error('Erreur lors de la copie : ', err);
    });

};

var tooltipTimeout;

var getTooltipPosition = function(rect, $tooltip, position) {
    var pos = {};
    var tooltipWidth = $tooltip.outerWidth();
    var tooltipHeight = $tooltip.outerHeight();
    var addedMarginPx = 20 ;
    switch (position) {
        case 'top-left':
            pos.left = (rect.right - tooltipWidth) - addedMarginPx + 'px';
            pos.top = (rect.top + window.scrollY - tooltipHeight) + 'px';
            break;
        case 'top-right':
            pos.left = rect.left + addedMarginPx + 'px';
            pos.top = (rect.top + window.scrollY - tooltipHeight) + 'px';
            break;
        case 'bottom-left':
            pos.left = (rect.right - tooltipWidth - addedMarginPx)  + 'px';
            pos.top = (rect.bottom + window.scrollY) + 'px';
            break;

        case 'bottom-right':
            pos.left = rect.left + addedMarginPx + 'px';
            pos.top = (rect.bottom + window.scrollY) + 'px';
            break;
        default:
            pos.left = rect.left + 'px';
            pos.top = (rect.bottom + window.scrollY) + 'px';
            break;
    }
    return pos;
};

var setTooltipPosition = function(e, $tooltip, $helpIcon){
    const rect = e.target.getBoundingClientRect();
    const position = $helpIcon.data('tooltip_position');
    const pos = getTooltipPosition(rect, $tooltip, position);
    $tooltip.css(pos);
};

var handleHelpIconMouseEnter = function(e, $helpIcon){
    console.log("handleHelpIconMouseEnter");

    const helpId = $helpIcon.data('help_id');
    const content = $helpIcon.data('tooltip_content');

    let $tooltip = $('#' + helpId);

    if ($tooltip.length === 0) {
        $tooltip = $('<div id="' + helpId + '" class="tooltip"></div>').appendTo('body');
        
        if (content) {
            e.stopImmediatePropagation();
            console.log("content = %o", content);
            if (content.startsWith('#')) {
                $tooltip.html($(content).html());
            } else {
                $tooltip.html(content);
            }
            setTooltipPosition(e, $tooltip, $helpIcon);
        }else{
            // Set the hx-target dynamically for the first time
            $helpIcon.attr('hx-target', '#' + helpId);
        }
    }else{
        // console.log("Existe déjà ");
    }

    // Cancel any pending timeout
    clearTimeout(tooltipTimeout);
    
    $tooltip.fadeIn(200);
};

var handleHelpIconMouseLeave = function(e, $helpIcon){
    console.log("handleHelpIconMouseLeave");

    const helpId = $helpIcon.data('help_id');
    tooltipTimeout = setTimeout(function() {
        $('#' + helpId).fadeOut(150);
    }, 300);
};

var handleTooltipMouseEnter = function(e, $helpIcon){
    console.log("handleTooltipMouseEnter");
    clearTimeout(tooltipTimeout);
};

var handleTooltipMouseLeave = function(e, $tooltip){
    console.log("handleTooltipMouseLeave");
    $tooltip.fadeOut(150);
};

var handleTooltipHTMXAfterLoad = function(e, $helpIcon){
    console.log("handleTooltipHTMXAfterLoad");
    const helpId = $(e.detail.target).attr('id');
    const response = e.detail.xhr.responseText;
    const data = JSON.parse(response);
    $tooltip =  $('#' + helpId);
    setTooltipPosition(e, $tooltip, $helpIcon);
    $tooltip.html(data.content);

};

const handleScrollTriggerTarget = function(e, $scrollTriggerClicked){
    var scrollType = $scrollTriggerClicked.data('scroll_type');
    var scrollTarget = $scrollTriggerClicked.data('scroll_target');

    if (scrollType === 'bottom') {
        $('html, body').animate({
            scrollTop: $(scrollTarget).offset().top + $(scrollTarget).outerHeight(true)
        }, 10);
    } else if (scrollType === 'top') {
        $('html, body').animate({
            scrollTop: $(scrollTarget).offset().top
        }, 10);
    }
};

console.log("Loaded : common_ui_handlers.js");
