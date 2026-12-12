"""Append rows to Google Sheets NG Tracker.

Requires credentials.json (service account) next to the exe.
Never commit credentials.json. The sheet ID is in config.json.
"""
import gspread

SPREADSHEET_ID = "1TzMRdXDtrE6FyuWPs6mo8wP7jT94D4HsPRQh_R_i4Rg"

def append_rows(rows, credentials_path="credentials.json"):
    gc = gspread.service_account(filename=credentials_path)
    sh = gc.open_by_key(SPREADSHEET_ID)
    ws = sh.worksheet("NG_Tracker")
    ws.append_rows(rows, value_input_option="USER_ENTERED")
    return len(rows)
