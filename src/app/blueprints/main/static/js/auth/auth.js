
$(function() {
    console.log( "Document Ready from : auth.js" );
    
    /*--------------------------------------------
        ASSIGNATION DES GESTIONNAIRES D'EVENEMENTS
    ----------------------------------------------*/
    $(document).on("click", ".connect_btn", function(e){ handleSubmitForm(e, $(this)); });
        
});

const handleSubmitForm = function(e, $buttonClicked){

    e.preventDefault(); // No submitting the form because it is ajax handled
    initWaitingPopup(title="Connexion");
    const ajaxUrl = $buttonClicked.data("action_http_url");
    const data = {
        "email" : $("#email").val().trim(),
        "password" : $("#password").val().trim(),
        "redirect_url" : $buttonClicked.data("redirect_url")
    };

    $.ajax({
        url: ajaxUrl,
        contentType: "application/json",
        method : "POST",
        data : JSON.stringify(data),
        success: function(result){
            hideOverlay(afterDelay = 0, callback = function(){
                $("#login_card .card-content").html(result.html_response);
                // redirect after login 
                setTimeout(function(){
                    window.location.href = result.redirect_url;
                }, 2000);
            });

        },
        error:function(err){
            console.log("IN ERROR %o", err);
            // Only handle business errors, Internal exceptions are genericaly handled
            handleAPIError(err);
        }
    });

};

console.log("Loaded : auth.js");
