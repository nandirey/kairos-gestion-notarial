import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build

creds_info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
creds = service_account.Credentials.from_service_account_info(
    creds_info, scopes=['https://www.googleapis.com/auth/drive', 'https://www.googleapis.com/auth/documents']
)

drive = build('drive', 'v3', credentials=creds)
docs = build('docs', 'v1', credentials=creds)

parent_id = '1W48N4LPuGey9VyghqsZTmP8DW5mQvIpi'

print("1. Creating document via Drive API inside the shared folder...")
try:
    file = drive.files().create(body={
        'name': 'API Test Document (In Folder)',
        'mimeType': 'application/vnd.google-apps.document',
        'parents': [parent_id]
    }).execute()
    doc_id = file.get('id')
    print("Document created! ID:", doc_id)
except Exception as e:
    print("Failed to create document in folder:", e)
