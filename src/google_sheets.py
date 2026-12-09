import os

from google.oauth2 import service_account
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


def build_sheets_service():
    credential_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not credential_path:
        raise ValueError(
            "Set GOOGLE_APPLICATION_CREDENTIALS to the path of a service account JSON key."
        )
    credentials = service_account.Credentials.from_service_account_file(
        credential_path, scopes=SCOPES
    )
    return build("sheets", "v4", credentials=credentials)
