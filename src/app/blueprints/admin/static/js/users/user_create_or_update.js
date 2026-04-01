$(function() {
    console.log( "Document Ready from : Users Create or Update." );
    
    /*--------------------------------------------
        ASSIGNATION DES GESTIONNAIRES D'EVENEMENTS
    ----------------------------------------------*/ 
    $("input, select, textarea").on("input", function(e){ handleInputChange(e, $(this)); });
    $(document).on("click","tr[data-editable='true']", function(e){ handleInputChange(e, $(this)); });
    $(document).on("click", "#main_action_button", function(e){ handleRevolutionUserCreateOrUpdateSubmitFormButtonClick(e); });

});


const handleInputChange = function(e, $inputChanged){
    //console.log("handleInputChange from %o", $inputChanged);
    var hasInputsChangedStatus = hasInputsChanged(".form_fields_wrapper input, .form_fields_wrapper select:visible, .form_fields_wrapper .complex_selector, .form_fields_wrapper textarea, .form_fields_wrapper .check");
    //console.log("Changed ? %o", hasInputsChangedStatus);
    if(hasInputsChangedStatus){
        // enable button
        $("#main_action_button").removeAttr("disabled")
    }else{
        // disable button
        $("#main_action_button").attr("disabled","")
    }
};

var handleRevolutionUserCreateOrUpdateSubmitFormButtonClick = function(e){
    e.preventDefault();
    let mode = $("form").data("mode");
    let action = $("#main_action_button").data("action");
    action = action.replace(/'/g, '"');
    action = JSON.parse(action);
    let popupTitle = "Création de l'utilisateur";
    if(mode == PROCESSING_MODE.UPDATE){
        popupTitle = "Mise à jour de l'utilisateur"
        var userId = $("#user_id").data("raw-value");
    }
    initWaitingPopup(title=popupTitle);
    data = {
        "email" : $("#email").val().trim(),
        "firstname" : $("#firstname").val().trim(),
        "lastname" : $("#lastname").val().trim(),
        "password" : $("#password").val().trim(),
        "assigned_roles" : getTableSelectedCustomCheckBoxes("#assigned_roles")
    };

    $.ajax({
        url: action.action_http_url, 
        dataType : "json",
        contentType: "application/json",
        data : JSON.stringify(data),
        method : action.action_http_verb,
        success: function(result){
            flashMessage(result, "ok");
            if(result.generated_password != undefined && result.generated_password != ""){
                $(".popup-icon-cancel").remove();
                let template = `Voici le mot de passe qui a été généré pour le nouvel utilisateur :<br>
                <p class='rounded_white_bg txt_center'>
                <span class="font_weight_600">${result.generated_password}</span>
                    <span 
                    style='margin-left:10px;'
                    class='copy_to_clipboard material-icon-clipboard cursor_pointer font_size_20' 
                    data-text_to_copy='${result.generated_password}' 
                    data-copy_popup_message='Mot de passe copié !'></span>
                </p>
                <br>
                Copiez-le  car il ne sera pas réaffiché.`;
                replacePopupContent(template);
                replacePopupButtons(
                {
                    buttonsAlignment : "right",
                    buttons : [{
                        id : "user_create_confirm_password_copied_button",
                        text : "Je confirme avoir copié le mot de passe",
                        class: "button_blue",
                        callback : function(){
                            window.location.href = result.redirect_url;
                        }
                    }]
                });
            }else{
                setTimeout(function(){
                    window.location.href = result.redirect_url;
                },1000);
            }
        },
        error:function(err){
            console.log("IN ERROR %o", err.responseJSON);
            handleAPIError(err);
        }
    });
};

console.log("Loaded : users_create_or_update.js");