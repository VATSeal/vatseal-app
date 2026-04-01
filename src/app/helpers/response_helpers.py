"""Méthode pour les réponses"""
import json
import os
from datetime import datetime, date
from flask import current_app, send_file, request
from app.helpers.error_helpers import page_not_found

class JSONEncoderWithISODateTime(json.JSONEncoder):
    """
    JSONEncoderWithISODateTime is a custom JSON encoder that serializes datetime and date objects to ISO 8601 format.

    This class extends the default JSONEncoder to handle datetime and date objects, 
    converting them to their ISO 8601 string representation. 
    This is useful for ensuring that date and time information is properly formatted when converting Python objects to JSON.

    Methods:
        default(o):
            Overrides the default method to check if the object is an instance of datetime or date.
            If so, it returns the ISO 8601 string representation of the object.
            Otherwise, it calls the superclass's default method.

    Example:
        encoder = JSONEncoderWithISODateTime()
        json_data = encoder.encode({"date": datetime.now()})
        print(json_data)  # Output will be something like: {"date": "2023-10-05T14:48:00.000Z"}
    """
    def default(self, o):
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        return super().default(o)

def send_file_from_current_app_directory(file_directory: str, file_name: str):
    """
    Sends a file from the current application's directory.

    Args:
        file_directory (str): The directory where the file is located.
        file_name (str): The name of the file to be sent.

    Returns:
        Response: A Flask response object to send the file or a 404 page if the file is not found.
    """


    file_path = f"{current_app.root_path}{file_directory}{file_name}"

    #check for force download

    force_download_param = request.args.get("force_download")
    force_download = not force_download_param is None

    # check if file exists
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=force_download)
    else:
        return page_not_found(file_path)

## For console output
print(" - Loaded module : "+__name__)
