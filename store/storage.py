from django.conf import settings
from django.core.files.storage import FileSystemStorage

class CatalogStorage(FileSystemStorage):
    """Published sample images are shipped with the versioned static catalog."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, base_url=settings.STATIC_URL, **kwargs)
