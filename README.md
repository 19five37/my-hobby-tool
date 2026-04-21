# Daily Photo Calendar

This is a beginner-friendly Streamlit app to save one photo per day.

## What it does
- Uploads a photo from your phone/computer
- Compresses the photo automatically to save space
- Stores one photo per user per day
- Shows a calendar view with photo previews
- Supports an additional contributor user

## Project files
- `app.py` - main Streamlit app
- `helpers.py` - reusable helper functions
- `data/entries.json` - saved photo metadata
- `data/users.json` - list of users
- `uploads/compressed/` - compressed images

## Setup
1. Open a terminal in this project folder.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Start the app:
   - `streamlit run app.py`
4. Open the local URL shown in terminal.

## Notes
- You can add one extra contributor from the sidebar.
- Rule: one photo per user per date.
- Data is stored locally in this folder.
