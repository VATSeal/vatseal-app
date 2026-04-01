
var handleAPIError = function(err, businessErrorHandler=null){

    // check if error is JSON
    if (!isJSON(err.responseText)) {
        // response is not JSON
        hideOverlayAndFlashMessage({message : `
        L'erreur retournée par l'API n'est pas interprétable.<br>Rapprochez-vous d'un administrateur. (API-ERROR-NOT-JSON)
        `}, type="error", reload=false, stayFor=5000);
    } else {
        // if error is JSON we can format it nicely
        errorType = err.responseJSON.errorType;
        switch(errorType){
            case ERROR_TYPE.BUSINESS:{            
                if(businessErrorHandler != null){
                    businessErrorHandler(err.responseJSON.errors);
                }else{
                    formattedErrors = "--ERRORS-NOT-FORMATTED--";
                    // find property to format :
                    if(err.responseJSON.hasOwnProperty("errorMessage")){
                        formattedErrors = formatErrors(err.responseJSON.errorMessage);
                    } else if(err.responseJSON.hasOwnProperty("errorDisplayMessage")){
                        formattedErrors = formatErrors(err.responseJSON.errorDisplayMessage);
                    } else{
                        formattedErrors = formatErrors(err.responseJSON.errors);
                    }

                    // change popup content
                    setErrorPopup(formattedErrors);
                }

                break;
            }
            case ERROR_TYPE.EXCEPTION:
            default:{
                hideOverlayAndFlashMessage(err, type="error", reload=false, stayFor=5000);
                break;
            }
            
        }
    }
    
};

var formatErrors = function(errors, wrapErrorStringWithSpan = true){
    console.log("Errors : %o", errors);
    if(typeof errors === 'string' || errors instanceof String){
        // error is a string
        var template = `<p class="error_message_paragraph">{0}</p>`;
        if(wrapErrorStringWithSpan){
            template = template = `<p class="error_message_paragraph">
            <span class="error_message_text">{0}</span>
            </p>`
        }
        return template.format(errors);
    }else{
        // Probably an array
        var template = `<ul class="error_list">
        {0}
        </ul>`;

        var itemTemplate = `<li>{0}</li>`;
        let errorsTemplated = "";
            errors.forEach(error => {
            errorsTemplated += itemTemplate.format(error);
        });

        return template.format(errorsTemplated);
    }
    
   
};

var tryGetErrorMessageFromResponse = function(err){
    if(!isJSON(err.responseText)){
        return `L'erreur retournée par l'API n'est pas interprétable.<br>Rapprochez-vous d'un administrateur. (API-ERROR-NOT-JSON)`;
    }else{
        
        let baseObject = err;

        if(err.hasOwnProperty("responseJSON")){
            baseObject = err.responseJSON;
        }
        
        //console.log(baseObject);

        if(baseObject.hasOwnProperty("message")){
            return baseObject.message;
        }else if(baseObject.hasOwnProperty("errorMessage")){
            return baseObject.errorMessage;
        }else if(baseObject.hasOwnProperty("errorDisplayMessage")){
            return baseObject.errorDisplayMessage;        
        }else if(baseObject.hasOwnProperty("errors")){

            if(baseObject.errors.length == 1){
                return baseObject.errors[0];
            }else{
                return formatErrors(baseObject.errors);        
            }
        }else{
            return `L'erreur retournée par l'API est du bon type mais les attributs cherchés ne semblent pas être présents. <br>
            Rapprochez-vous d'un administrateur`;
        }
    }
};

console.log("Loaded : common_error_function.js");
