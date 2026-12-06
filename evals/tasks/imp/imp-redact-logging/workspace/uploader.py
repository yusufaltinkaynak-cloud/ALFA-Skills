"""Upload every file in a folder to the backup service."""
import os


def upload_folder(folder, send):
    """Call send(path) for each file in `folder`, in name order."""
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            send(path)
