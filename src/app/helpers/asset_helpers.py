"""Asset helpers"""
from flask import current_app
from flask_assets import Bundle

def register_bundles(array_of_bundle_tuples: list[tuple]):
    """
    Registers multiple asset bundles with the Flask application's asset environment.

    Args:
        array_of_bundle_tuples (list of tuples): A list where each tuple contains:
            - bundle_identifier (str): A unique identifier for the asset bundle.
            - bundle (Bundle): The asset bundle to be registered, which may include
                               JavaScript, CSS, or other static files.

    This function iterates over the provided list of bundle tuples and registers
    each asset bundle with the current Flask application's asset environment.
    After registration, each bundle is built, allowing the assets to be managed
    and served efficiently within the application.
    """
    for bundle_identifier, bundle in array_of_bundle_tuples:
        register_bundle(bundle_identifier, bundle)

def register_bundle(bundle_identifier : str, bundle: Bundle):
    """
    Registers a given asset bundle with the Flask application's asset environment.

    Args:
        bundle_identifier (str): A unique identifier for the asset bundle.
        bundle (Bundle): The asset bundle to be registered, which may include
                         JavaScript, CSS, or other static files.

    This function registers the provided asset bundle with the current Flask
    application's asset environment, allowing the assets to be managed and
    served efficiently. After registration, the bundle can be accessed and
    utilized within the application using the specified identifier.
    """
    current_app.assets.register(bundle_identifier, bundle)
    print(f" - Bundle {bundle_identifier} registered")
    bundle.build()
    print(f" - Bundle {bundle_identifier} built")

## For console output
print(" - Loaded module : "+__name__)
