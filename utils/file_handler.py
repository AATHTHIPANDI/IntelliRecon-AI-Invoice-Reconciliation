import os

UPLOAD_DIR = "uploads"


def create_upload_folder():
    """Create uploads folder if it doesn't exist."""
    os.makedirs(UPLOAD_DIR, exist_ok=True)


def save_uploaded_file(uploaded_file):
    """
    Save uploaded file and return the file path.
    """
    create_upload_folder()

    file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return file_path