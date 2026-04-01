"""Flask Threading"""
from threading import Thread
from flask import current_app

class FlaskThread(Thread):
    """
    A thread class that ensures the Flask application context is available within the thread.

    This class extends the standard threading.Thread class to include the Flask application context,
    allowing Flask-specific operations to be performed within the thread.

    Attributes:
        app: The Flask application context.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.app = current_app._get_current_object()

    def run(self):
        with self.app.app_context():
            super().run()


### For console output
print(" - Loaded module : "+__name__)
