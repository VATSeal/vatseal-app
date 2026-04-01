class MimeType:
    """
    The MimeType class provides a collection of common MIME types and a utility method
    to retrieve the MIME type based on a file extension.

    Attributes:
        CSV (str): MIME type for CSV files.
        EXCEL (str): MIME type for Excel files.
        WORD (str): MIME type for Word documents.
        PDF (str): MIME type for PDF documents.
        PLAIN_TEXT (str): MIME type for plain text files.
        HTML (str): MIME type for HTML files.
        JSON (str): MIME type for JSON files.
        XML (str): MIME type for XML files.
        JPEG (str): MIME type for JPEG images.
        PNG (str): MIME type for PNG images.
        GIF (str): MIME type for GIF images.
        BMP (str): MIME type for BMP images.
        TIFF (str): MIME type for TIFF images.
        MP3 (str): MIME type for MP3 audio files.
        MP4 (str): MIME type for MP4 video files.
        ZIP (str): MIME type for ZIP archives.
        GZIP (str): MIME type for GZIP archives.

    Methods:
        get_mime_type(extension: str) -> str:
            Get the MIME type based on the file extension.

            Args:
                extension (str): The file extension (e.g., 'csv', 'pdf').

            Returns:
                str: The corresponding MIME type or None if not found.
    """
    CSV = 'text/csv'
    EXCEL = 'application/vnd.ms-excel'
    WORD = 'application/msword'
    PDF = 'application/pdf'
    PLAIN_TEXT = 'text/plain'
    HTML = 'text/html'
    JSON = 'application/json'
    XML = 'application/xml'
    JPEG = 'image/jpeg'
    PNG = 'image/png'
    GIF = 'image/gif'
    BMP = 'image/bmp'
    TIFF = 'image/tiff'
    MP3 = 'audio/mpeg'
    MP4 = 'video/mp4'
    ZIP = 'application/zip'
    GZIP = 'application/gzip'

    @staticmethod
    def get_mime_type(extension: str) -> str:
        """Get the MIME type based on the file extension.

        Args:
            extension (str): The file extension (e.g., 'csv', 'pdf').

        Returns:
            str: The corresponding MIME type or None if not found.
        """
        extension = extension.lower()
        mime_types = {
            'csv': MimeType.CSV,
            'xls': MimeType.EXCEL,
            'xlsx': MimeType.EXCEL,
            'doc': MimeType.WORD,
            'docx': MimeType.WORD,
            'pdf': MimeType.PDF,
            'txt': MimeType.PLAIN_TEXT,
            'html': MimeType.HTML,
            'json': MimeType.JSON,
            'xml': MimeType.XML,
            'jpeg': MimeType.JPEG,
            'jpg': MimeType.JPEG,
            'png': MimeType.PNG,
            'gif': MimeType.GIF,
            'bmp': MimeType.BMP,
            'tiff': MimeType.TIFF,
            'mp3': MimeType.MP3,
            'mp4': MimeType.MP4,
            'zip': MimeType.ZIP,
            'gz': MimeType.GZIP,
            'gzip': MimeType.GZIP
        }
        return mime_types.get(extension, None)

    @staticmethod
    def forge_content_type_dict(mime_type: str, existing_headers_dict: dict = None) -> dict:
        """
        Forge a dictionary for the Content-Type header.

        This method creates a dictionary with a single key-value pair where the key is
        "Content-Type" and the value is the provided MIME type. If an existing dictionary
        is provided, the Content-Type is added to it.

        Args:
            mime_type (str): The MIME type to be set in the Content-Type header.
            existing_headers_dict (dict, optional): An existing dictionary to which the
            Content-Type will be added. Defaults to None.

        Returns:
            dict: A dictionary with the Content-Type header set to the specified MIME type.
        """
        if existing_headers_dict:
            existing_headers_dict["Content-Type"] = mime_type
            return existing_headers_dict

        return {"Content-Type": mime_type}

## For console output
print(" - Loaded module : "+__name__)
