import importlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

google = MagicMock()
google_oauth2 = MagicMock()
google_api = MagicMock()
google_discovery = MagicMock()
with patch.dict(sys.modules, {
    "google": google,
    "google.oauth2": google_oauth2,
    "googleapiclient": google_api,
    "googleapiclient.discovery": google_discovery,
    "pandas": MagicMock(),
    "text_util": MagicMock(),
}):
    sheets = importlib.import_module("google_sheets")
    sheet_to_model = importlib.import_module("sheet_to_model")
    quickstart = importlib.import_module("google_drive_quickstart")


class GoogleSheetsTests(unittest.TestCase):
    def setUp(self):
        google_oauth2.service_account.Credentials.from_service_account_file.reset_mock(
            side_effect=True
        )
        google_discovery.build.reset_mock()

    def test_service_account_credentials_and_read_only_scope(self):
        credential_loader = google_oauth2.service_account.Credentials.from_service_account_file
        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": "/private/key.json"}):
            service = sheets.build_sheets_service()
        credential_loader.assert_called_once_with(
            "/private/key.json",
            scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"],
        )
        google_discovery.build.assert_called_once_with(
            "sheets", "v4", credentials=credential_loader.return_value
        )
        self.assertIs(service, google_discovery.build.return_value)

    def test_missing_credentials_fails_explicitly(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "GOOGLE_APPLICATION_CREDENTIALS"):
                sheets.build_sheets_service()
        google_discovery.build.assert_not_called()

    def test_credential_error_propagates(self):
        loader = google_oauth2.service_account.Credentials.from_service_account_file
        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": "/missing.json"}), \
             patch.object(loader, "side_effect", FileNotFoundError("missing")):
            with self.assertRaises(FileNotFoundError):
                sheets.build_sheets_service()
        google_discovery.build.assert_not_called()

    def test_model_reader_uses_service_account_without_data_source_flag(self):
        service = MagicMock()
        service.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {
            "values": [["column"], ["value"]]
        }
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(sheet_to_model, "build_sheets_service", return_value=service) as build:
            sheet_to_model.read_google_sheet("sheet-id", "Sheet1!A1:A2")
        build.assert_called_once_with()
        service.spreadsheets.return_value.values.return_value.get.assert_called_once_with(
            spreadsheetId="sheet-id", range="Sheet1!A1:A2"
        )
        sheet_to_model.pd.DataFrame.assert_called_with([["value"]], columns=["column"])

    def test_model_reader_pads_short_rows_to_header_width(self):
        service = MagicMock()
        service.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {
            "values": [["Category", "Parameter Name", "Enum"], ["Demographics", "age_min"]]
        }
        with patch.object(sheet_to_model, "build_sheets_service", return_value=service):
            sheet_to_model.read_google_sheet("sheet-id", "Sheet1!A1:C2")
        sheet_to_model.pd.DataFrame.assert_called_with(
            [["Demographics", "age_min", None]],
            columns=["Category", "Parameter Name", "Enum"],
        )

    def test_quickstart_uses_service_account(self):
        service = MagicMock()
        service.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {
            "values": []
        }
        with patch.object(quickstart, "build_sheets_service", return_value=service) as build:
            quickstart.main()
        build.assert_called_once_with()
        service.spreadsheets.return_value.values.return_value.get.assert_called_once_with(
            spreadsheetId=quickstart.SAMPLE_SPREADSHEET_ID,
            range=quickstart.SAMPLE_RANGE_NAME,
        )

    def test_quickstart_prints_short_and_empty_rows(self):
        service = MagicMock()
        service.spreadsheets.return_value.values.return_value.get.return_value.execute.return_value = {
            "values": [["Parameter Name", "", "", "", "MaxLength"], ["age_min", "", "", "", "10"], ["age_max"], []]
        }
        output = io.StringIO()
        with patch.object(quickstart, "build_sheets_service", return_value=service), \
             patch("sys.stdout", output):
            quickstart.main()
        self.assertIn("age_min, 10", output.getvalue())
        self.assertIn("age_max, ", output.getvalue())


if __name__ == "__main__":
    unittest.main()
