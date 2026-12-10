from src.google_sheets import build_sheets_service

# The ID and range of a sample spreadsheet.
SAMPLE_SPREADSHEET_ID = "1hpPyjNbRXZFSSo6YwOYaDEZRhE43SROI6A6fs3rgoXc"
SAMPLE_RANGE_NAME = "'GEARBOx v5'!A1:F113"


def main():
    """Read values from the sample spreadsheet using a service account."""
    service = build_sheets_service()

    sheet = service.spreadsheets()
    result = (
        sheet.values()
        .get(spreadsheetId=SAMPLE_SPREADSHEET_ID, range=SAMPLE_RANGE_NAME)
        .execute()
    )
    values = result.get("values", [])

    if not values:
        print("No data found.")
        return

    print("Columns A and E:")
    for row in values:
        column_a = row[0] if row else ""
        column_e = row[4] if len(row) > 4 else ""
        print(f"{column_a}, {column_e}")


if __name__ == "__main__":
    main()