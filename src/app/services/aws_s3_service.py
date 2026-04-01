"""Service pour intergir avec les buckets S3 via la librairie BOTO3"""
import boto3
from app.app_referentials.config_keys import ConfigKey, get_config_val

class AWSS3Service:
    """Classe pour gérer le téléchargement des fichiers sur S3
    """
    def __init__(self):
        aws_access_key_id = get_config_val(ConfigKey.AWS_ACCESS_KEY_ID)
        aws_secret_access_key = get_config_val(ConfigKey.AWS_SECRET_ACCESS_KEY)
        region_name = get_config_val(ConfigKey.AWS_REGION)

        self.s3_client = boto3.client('s3', aws_access_key_id=aws_access_key_id, aws_secret_access_key=aws_secret_access_key, region_name=region_name)

    def put_file(self, file_bytes : bytes, file_mime_type : str, file_name : str, s3_folder_uri : str, s3_bucket_name : str):
        """Uploade un fichier sur AWS S3

        Args:
            file_bytes (bytes): Ocets du fichier à uploader
            file_mime_type (str): Type MIME du fichier
            file_name (str): Nom du fichier
            s3_folder_uri (str): Dossier S3 de destination
            s3_bucket_name (str): Bucket S3 de destination
        """
        # Concatenate the S3 folder URI and file name to create the S3 object key
        s3_object_key = f"{s3_folder_uri}{file_name}"

        # Specify the Content-Type header based on the provided mime type
        extra_args = {'ContentType': file_mime_type}

        #print(f"Object key : {s3_object_key}")
        #print(f"extra args : {extra_args}")

        # Upload the file to S3
        self.s3_client.put_object(Body=file_bytes, Bucket=s3_bucket_name, Key=s3_object_key, **extra_args)

    def create_folder(self, s3_bucket_name : str, s3_folder_uri : str):
        """Créée un dossier dans un bucket AWS S3

        Args:
            s3_bucket_name (str): Bucket S3
            s3_folder_uri (str): Dossier S3 a créer
        """
        self.s3_client.put_object(Bucket=s3_bucket_name, Key=s3_folder_uri, Body='')

    def delete_file(self, file_name : str, s3_folder_uri, s3_bucket_name : str):
        """Supprime un fichier d'un bucket AWS S3

        Args:
            file_name (str): Nom du fichier
            s3_folder_uri (_type_): Dossier S3
            s3_bucket_name (str): Bucket S3
        """
        s3_object_key = f"{s3_folder_uri}{file_name}"
        self.s3_client.delete_object(Bucket=s3_bucket_name, Key=s3_object_key)

## For console output
print(" - Loaded module : "+__name__)
