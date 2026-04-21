"""
Helper functions for the Daily Photo Calendar app.
These functions keep logic separate from the Streamlit UI.
"""

import json
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps


# File and folder constants used by the app.
DATA_FOLDER = Path("data")
UPLOAD_FOLDER = Path("uploads")
COMPRESSED_FOLDER = UPLOAD_FOLDER / "compressed"
ENTRIES_FILE = DATA_FOLDER / "entries.json"
USERS_FILE = DATA_FOLDER / "users.json"
FACE_CASCADE = cv2.CascadeClassifier(
    str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
)


def ensure_project_files_exist():
    """Create required folders and starter JSON files if missing."""
    DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    COMPRESSED_FOLDER.mkdir(parents=True, exist_ok=True)

    if not ENTRIES_FILE.exists():
        save_entries([])

    if not USERS_FILE.exists():
        save_users(["Mama"])
    else:
        users = load_users()
        if "Owner" in users and "Mama" not in users:
            users = ["Mama" if user_name == "Owner" else user_name for user_name in users]
            save_users(users)


def load_entries():
    """Load all saved photo entries from JSON file."""
    with open(ENTRIES_FILE, "r", encoding="utf-8") as file_handle:
        return json.load(file_handle)


def save_entries(entries):
    """Save all photo entries to JSON file."""
    with open(ENTRIES_FILE, "w", encoding="utf-8") as file_handle:
        json.dump(entries, file_handle, indent=2)


def load_users():
    """Load users list from JSON file."""
    with open(USERS_FILE, "r", encoding="utf-8") as file_handle:
        return json.load(file_handle)


def save_users(users):
    """Save users list to JSON file."""
    with open(USERS_FILE, "w", encoding="utf-8") as file_handle:
        json.dump(users, file_handle, indent=2)


def sanitize_name(raw_name):
    """Convert a name into a safe filename part."""
    safe_characters = []
    for character in raw_name.strip():
        if character.isalnum() or character in ["-", "_"]:
            safe_characters.append(character.lower())
        elif character == " ":
            safe_characters.append("_")
    return "".join(safe_characters) or "user"


def compress_uploaded_photo(uploaded_file, max_width=1200, quality=75):
    """
    Compress uploaded image using Pillow.
    - max_width keeps image size reasonable.
    - quality controls JPEG compression.
    """
    uploaded_file.seek(0)
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image).convert("RGB")

    if image.width > max_width:
        resize_ratio = max_width / image.width
        new_height = int(image.height * resize_ratio)
        image = image.resize((max_width, new_height))

    memory_buffer = BytesIO()
    image.save(memory_buffer, format="JPEG", optimize=True, quality=quality)
    memory_buffer.seek(0)
    uploaded_file.seek(0)
    return memory_buffer


def detect_photo_orientation(uploaded_file):
    """
    Detect photo orientation using faces first, then fallback to image shape.
    This handles phone EXIF rotation correctly.
    """
    uploaded_file.seek(0)
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image).convert("RGB")
    width_value, height_value = image.size

    # Convert Pillow image into OpenCV format for face detection.
    image_array = np.array(image)
    grayscale_array = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)

    face_boxes = FACE_CASCADE.detectMultiScale(
        grayscale_array,
        scaleFactor=1.1,
        minNeighbors=4,
        minSize=(40, 40),
    )

    if len(face_boxes) > 0:
        # Use face center spread to infer layout when faces are present.
        center_x_values = []
        center_y_values = []
        for x_value, y_value, box_width, box_height in face_boxes:
            center_x_values.append(x_value + (box_width / 2))
            center_y_values.append(y_value + (box_height / 2))

        spread_x = max(center_x_values) - min(center_x_values)
        spread_y = max(center_y_values) - min(center_y_values)

        if spread_x > (spread_y * 1.2):
            uploaded_file.seek(0)
            return "landscape"

        if spread_y > (spread_x * 1.2):
            uploaded_file.seek(0)
            return "portrait"

    uploaded_file.seek(0)

    if width_value > height_value:
        return "landscape"

    if height_value > width_value:
        return "portrait"

    return "square"


def build_photo_filename(selected_date, selected_user):
    """Build stable filename from date and user."""
    safe_user = sanitize_name(selected_user)
    return f"{selected_date.isoformat()}_{safe_user}.jpg"


def add_entry_if_allowed(selected_date, selected_user, uploaded_file, caption_text):
    """
    Save photo entry only if this user has not saved on that date.
    Returns (success, message).
    """
    entries = load_entries()
    date_text = selected_date.isoformat()

    for entry in entries:
        if entry["date"] == date_text and entry["user"] == selected_user:
            return (
                False,
                f"{selected_user} already saved a photo for {date_text}. "
                "Only one photo per user per day is allowed.",
            )

    orientation_value = detect_photo_orientation(uploaded_file)
    compressed_photo_buffer = compress_uploaded_photo(uploaded_file)
    photo_filename = build_photo_filename(selected_date, selected_user)
    photo_path = COMPRESSED_FOLDER / photo_filename

    with open(photo_path, "wb") as file_handle:
        file_handle.write(compressed_photo_buffer.read())

    new_entry = {
        "date": date_text,
        "user": selected_user,
        "photo_path": str(photo_path),
        "caption": caption_text.strip(),
        "orientation": orientation_value,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
    }
    entries.append(new_entry)
    save_entries(entries)

    return True, f"Saved photo for {selected_user} on {date_text}."


# This function deletes one saved photo entry for a specific user and date.
def delete_entry_for_user_and_date(selected_date, selected_user):
    """Delete one photo entry and its image file. Returns (success, message)."""
    entries = load_entries()
    date_text = selected_date.isoformat()
    updated_entries = []
    matching_entry = None

    for entry in entries:
        is_match = entry.get("date") == date_text and entry.get("user") == selected_user
        if is_match and matching_entry is None:
            matching_entry = entry
            continue
        updated_entries.append(entry)

    if matching_entry is None:
        return False, f"No saved photo found for {selected_user} on {date_text}."

    photo_path_value = matching_entry.get("photo_path", "")
    if photo_path_value:
        photo_path = Path(photo_path_value)
        if photo_path.exists():
            photo_path.unlink()

    save_entries(updated_entries)
    return True, f"Deleted photo for {selected_user} on {date_text}."


def get_entry_for_day(entries, day_date, selected_user_filter):
    """
    Find one entry for a specific day.
    If selected_user_filter is 'All users', return the first matching entry.
    """
    day_text = day_date.isoformat()
    for entry in entries:
        if entry["date"] != day_text:
            continue

        if selected_user_filter == "All users":
            return entry

        if entry["user"] == selected_user_filter:
            return entry

    return None


def get_available_years(entries):
    """Return sorted list of years from existing entries."""
    years = set()
    for entry in entries:
        try:
            year_value = date.fromisoformat(entry["date"]).year
            years.add(year_value)
        except ValueError:
            continue

    if not years:
        years.add(date.today().year)

    return sorted(list(years))

