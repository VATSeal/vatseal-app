var hideOverlay = function(afterDelay=0,callback = null, destroy=true){
    $(".overlay_popup").fadeOut(200, function(e){
        $(".overlay").fadeOut(200,function(e){
            if(destroy){
                $(".overlay").remove();
            }
            if(callback!= null){
                callback();
            }
        });

    });
}

var cancelButton = function(){
    //console.log("Call to cancelbutton generate");
    return {
        text: "Annuler",
        class: "button_outline_red",
        callback: function() {
            console.log("Button 'Annuler' clicked! ");
            hideOverlay();
        }
    };
};

var waitingPopupContent = `<div class="overlay_popup_waiting txt_center" style="padding:30px;">
<p><i class="material-symbols-outlined animate-spin big-loader-icon"></i></p>
<p>{0}</p></div>`;

var setWaitingPopup = function(message="Traitement en cours, merci de patienter...", callback= null){
    $(".overlay_popup_waiting").remove();
    $(".overlay .overlay_popup_content, .overlay .overlay_popup_button_zone").remove();
    $("[data-action='cancel']").hide();
    waitingContent = waitingPopupContent.format(message);
    $(".overlay_popup_titlebar").after(waitingContent);

    if(callback!=null){
        callback();
    }
};

var initWaitingPopup = function(title = "Veuillez patienter", message = "Traitement en cours, merci de patienter...", callback = null){
    let popup = $(document).initOverlayPopup({
        title: title,
        content: message,
        buttons: [],        
    });
       
    popup.show();
    setWaitingPopup(message, callback);
}

var hideOverlayAndFlashMessage = function(json, type="info", reload=false, stayFor=3000){

    if(json.hasOwnProperty('responseJSON')){
        // error case
        if(json.responseJSON.hasOwnProperty('errorDisplayMessage')){
            hideOverlay(flashMessage(json.responseJSON.errorDisplayMessage, "error", stayFor));
        }else if(json.responseJSON.hasOwnProperty('errorMessage')){
            hideOverlay(flashMessage(json.responseJSON.errorMessage, "error", stayFor));
        }else{
            hideOverlay(flashMessage(json.responseJSON.message, "error", stayFor));
        }
    }else{
        // standard case
        hideOverlay(flashMessage(json.message, type, stayFor));
    }

    if(reload !== false){
        setTimeout(function(){
            location.reload();
        }, reload);
    }
}

var flashMessage = function(message, type="info", hideAfter=1000){
    iconClass = "icon-info";

    if(message.hasOwnProperty('responseJSON')){
        message = message.responseJSON.errorMessage;
        type = "error"
    }else if(message.hasOwnProperty('message')){
        message = message.message;
    }else if(message.hasOwnProperty('errorDisplayMessage')){
        message = message.errorMessage;
        type = "error"
    }

    switch(type){
        case "ok":{
            iconClass = "icon-ok-circled2";
            break;
        }
        case "save":{
            iconClass = "icon-ok-floppy";
            break;
        }
        case "info":{
            iconClass = "icon-info-circled";
            break;
        }
        case "error":{
            iconClass = "icon-cancel";
            break;
        }
        default:{
            iconClass = type;
            type="";
        }
    }
    // Build the message 
    template = `
    <div class="flash_message {0}">
        <div class="flash_message_content_wrapper">
            <div class="flash_message_icon_wrapper">
                <span class="flash_message_icon {1}"></span>
            </div>
            <div class="flash_message_text_wrapper">
                <span class="flash_text_content">{2}</span>
            </div>
        </div>
    </div>
    `;
    formattedHTML = template.format(type, iconClass, message);
    $("body").prepend(formattedHTML);
    $(".flash_message").fadeIn(400, function(e){
        setTimeout(function(){
            $(".flash_message").slideUp(400,function(ee){
                $(this).remove();
            });
        }, hideAfter);
    });

};

var setErrorPopup = function(htmlErrors){
    $(".overlay_popup_waiting").remove();
    $(".overlay_popup_content").remove();
    $(".overlay_popup_button_zone").remove();
    var template = `<div class='overlay_popup_content error_content'>
    <p>Une ou plusieurs erreurs empêchent le processus de se terminer correctement :</p>
    {0}    
    <p>Si vous ne parvenez pas à résoudre ces erreurs et que vous êtes bloqué,<br> rapprochez-vous d'un administrateur.</p>
    <a class='button_blue float_right' data-action="overlay-cancel" href="javascript:;">J'ai compris</a>
    </div>`;
    $popupErrorContent = $(template.format(htmlErrors));
    $(".overlay_popup_titlebar").after($popupErrorContent);
};

const replacePopupTitle = function(){

};

const buildPopupButtonsZone = function(settings){

    if (settings.buttons && settings.buttons.length > 0) 
    {
        let $buttonZone = $("<div class='overlay_popup_button_zone'></div>");

        // Loop through the buttons and create them
        for (let i = 0; i < settings.buttons.length; i++)
        {
            let button = settings.buttons[i];
            
            let disabled_html = "";
            if(button.disabled !== undefined && button.disabled){
                disabled_html = "disabled";
            }
    
            let $button = $("<button "+disabled_html+"></button>").text(button.text);
            // Bind the button callback function to its click event
            $button.on("click", function(e){
                if(button.callback !== undefined){
                    button.callback();
                }
            });
    
            // Check if a custom class is provided for the button
            if (button.class) {
                $button.addClass(button.class);
            }

            if (button.id) {
                $button.attr("id", button.id);
            }
    
            // Append the button to the button zone
            $buttonZone.append($button);
        }
    
        // Set the button alignment class for the button zone
        switch (settings.buttonsAlignment) {
            case "center":
                $buttonZone.addClass("txt_center");
                break;
            case "right":
                $buttonZone.addClass("txt_right");
                break;
            case "left":
                $buttonZone.addClass("txt_left");
                break;
            // Default is left (no class needed)
            default:
                console.error("OverlayPopup : ["+settings.buttonsAlignment+"] Buttons alignment value unknown");
                break;
        }
    
        return $buttonZone;
    }else{
        return "";
    }
    
};

const replacePopupContent = function(content){
    $(".overlay_popup_waiting").remove();
    $(".overlay_popup_content").remove();
    $(".overlay_popup_button_zone").remove();
    let template = `<div class='overlay_popup_content'>{0}</div>`;
    $popupContent = $(template.format(content));
    $(".overlay_popup_titlebar").after($popupContent);
};

const replacePopupButtons = function(settings){
    $buttonsZone = buildPopupButtonsZone(settings);
    console.log($buttonsZone);
    if($buttonsZone != ""){
        $popup = $(".overlay_popup");
        $popup.append($buttonsZone);
    }
};

// jQuery plugin definition
(function($) {
    // Plugin function to initialize the pop-up with custom options
    $.fn.initOverlayPopup = function(options) {
        // Default options
        let defaults = {
            title: "Default Title",
            content: "<p>Default content, set { content: '' } in overlay popup options to hide this.</p>",
            overlay_id : '',
            waitingMessage : '',
            hide_popup_default_remove : true,
            buttons: [
                cancelButton()
                ,
                {
                    text: "Continuer",
                    class: "button_blue",
                    callback: function() {
                        console.log("Button 'Continuer' clicked!");
                    }
                }
            ],
            buttonsAlignment: "left" // Default button alignment is left
        };

        // Merge default options with user-provided options
        let settings = $.extend({}, defaults, options);

        // check for overlay_id
        if(settings.overlay_id == ''){
            //If empty we generate an id
            settings.overlay_id = uuidv4();
        }

        // Create the overlay and pop-up elements
        let $overlay = $("<div class='overlay' id='"+settings.overlay_id+"'></div>");
        let $popup = $("<div class='overlay_popup'></div>");
        let $titlebar = $("<div class='overlay_popup_titlebar'><h2>" + settings.title + "</h2><span class='material-icon-cancel popup-icon-cancel' data-action='overlay-cancel'></span></div>");
        let $content = $("<div class='overlay_popup_content'>" + settings.content + "</div>");

        // Append the titlebar and content to the popup
        if(settings.title.trim() != ""){
            $popup.append($titlebar);
        }
        
        if(settings.content != ''){
            $popup.append($content);
        }

        $buttonZone = buildPopupButtonsZone(settings);
        // Append the button zone to the popup
        if($buttonZone != ""){
            $popup.append($buttonZone);
        }
        // Append the popup to the overlay
        $overlay.append($popup);

        // Function to hide the overlay and remove it from the DOM
        function hideOverlay() {
            console.log("overlay_popup hide !");

            $popup.fadeOut(100, function() {
                $overlay.fadeOut(100, function() {
                    if(settings.hide_popup_default_remove==true){
                        console.log("overlay_popup destroy !");
                        $overlay.remove();
                    }
                });
            });
        }

        // Bind the hideOverlay function to the click event of the cancel button
        $(document).on("click", "[data-action='overlay-cancel']", hideOverlay);

        // Function to show the overlay and the popup
        function showOverlay() {
            //console.log("overlay_popup show ! %o", $overlay.html());
            $("body").prepend($overlay);
            $overlay.fadeIn(100);
            $popup.fadeIn(100);
        }

        // Check for waitingMessage
        if (settings.waitingMessage != '' ){
            waitingContent = waitingPopupContent.format(settings.waitingMessage);
            $overlay.find(".overlay .overlay_popup_content, .overlay .overlay_popup_button_zone, [data-action='cancel']").hide();
            $overlay.find(".overlay_popup").append(waitingContent);
        }
        // Return the showOverlay and hideOverlay functions as part of the plugin API
        return {
            show: showOverlay,
            hide: hideOverlay
        };
    };
})(jQuery);


var aboveElementTextPopup = function (element, message) {
    var $popup = $('<div class="copy-popup"></div>');
    $popup.text(message);
    $('body').append($popup);

    // Positionner la popup au-dessus de l'élément
    var pos = $(element).offset();
    $popup.css({
        top: pos.top - $popup.outerHeight() - 10,
        left: pos.left,
        display: 'block'
    });

    // Faire disparaître la popup après 1 seconde
    setTimeout(function() {
        $popup.fadeOut(300, function() { $(this).remove(); });
    }, 1000);
}

console.log("Loaded : overlay_popup.js");
