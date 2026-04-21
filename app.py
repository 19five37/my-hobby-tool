"""Main Streamlit app for Daily Photo Calendar."""

import calendar
from datetime import date
from pathlib import Path

import numpy as np
import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates
from PIL import Image

from helpers import (
    add_entry_if_allowed,
    delete_entry_for_user_and_date,
    ensure_project_files_exist,
    get_available_years,
    get_entry_for_day,
    load_entries,
    load_users,
    sanitize_name,
    save_users,
)


def apply_visual_theme(theme_name):
    """Apply simple font and button style choices."""
    theme_styles = {
        "Soft Blush (Minimal)": {
            "font_family": "'Poppins', 'Trebuchet MS', sans-serif",
            "button_bg": "#e8c7d1",
            "button_text": "#5f4a52",
        },
        "Cream Journal": {
            "font_family": "'Playfair Display', Georgia, serif",
            "button_bg": "#efe3dc",
            "button_text": "#5c4b42",
        },
        "Dusty Rose": {
            "font_family": "'DM Sans', Arial, sans-serif",
            "button_bg": "#d9b4bf",
            "button_text": "#4f3e45",
        },
        "Coquette Chic": {
            "font_family": "'Quicksand', 'Trebuchet MS', sans-serif",
            "button_bg": "#edd3db",
            "button_text": "#60474f",
        },
        "Editorial Modern": {
            "font_family": "'Manrope', Arial, sans-serif",
            "button_bg": "#e7dbe0",
            "button_text": "#4d3f45",
        },
    }

    selected_theme = theme_styles.get(theme_name, theme_styles["Soft Blush (Minimal)"])

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Manrope:wght@400;500;600&family=Playfair+Display:ital,wght@0,500;0,600;1,600&family=Poppins:wght@400;500;600&family=Quicksand:wght@400;500;600&display=swap');
        html, body, [class*="css"]  {{
            font-family: {selected_theme["font_family"]};
        }}
        .stApp {{
            background: linear-gradient(180deg, #fdf9fb 0%, #fbf5f8 220px, #f8f6f7 100%);
        }}
        .hero-wrap {{
            text-align: center;
            padding: 1.2rem 0 0.8rem 0;
        }}
        .hero-title {{
            font-size: 2rem;
            font-weight: 600;
            color: #55424a;
            margin-bottom: 0.2rem;
            letter-spacing: 0.2px;
        }}
        .hero-highlight {{
            color: #ba8093;
            font-style: italic;
            font-weight: 600;
        }}
        .hero-subtitle {{
            color: #8a737c;
            font-size: 0.88rem;
            margin-bottom: 0.35rem;
        }}
        .hero-ribbon {{
            font-size: 1rem;
            letter-spacing: 0.6rem;
            color: #cb9cac;
            margin-bottom: 0.35rem;
        }}
        .calendar-note {{
            color: #7e6870;
            font-size: 0.9rem;
        }}
        .sticker-strip {{
            display: flex;
            justify-content: center;
            gap: 8px;
            flex-wrap: wrap;
            margin: 0.3rem 0 0.9rem 0;
        }}
        .sticker-chip {{
            border: 1px solid #ecd9e1;
            border-radius: 999px;
            background: #fff7fa;
            color: #8a6673;
            font-size: 0.72rem;
            padding: 0.22rem 0.65rem;
            letter-spacing: 0.2px;
        }}
        [data-testid="stSidebar"] {{
            background: #faf3f6;
            border-right: 1px solid #efdee4;
        }}
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {{
            color: #6a535c;
        }}
        .stButton > button {{
            background-color: {selected_theme["button_bg"]};
            color: {selected_theme["button_text"]};
            border-radius: 9999px;
            border: 1px solid #e8d8de;
            padding: 0.38rem 0.75rem;
            font-weight: 500;
            font-size: 0.33rem;
            box-shadow: 0 1px 2px rgba(123, 92, 103, 0.08);
        }}
        .stButton > button:hover {{
            filter: brightness(0.97);
            border-color: #d8b8c3;
        }}
        .stFileUploader, .stDateInput, .stSelectbox, .stTextInput {{
            border-radius: 12px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_reference_style_header():
    """Render centered hero area inspired by screenshot style."""
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-ribbon">🎀 🎀 🎀</div>
            <div class="hero-title">freezing moments <span class="hero-highlight">everyday</span></div>
            <div class="hero-subtitle">your moments, one day at a time</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# This function renders a minimal sticker-strip inspired by the reference.
def render_sticker_strip():
    """Render decorative ribbon-style chips with a clean minimal look."""
    st.markdown(
        """
        <div class="sticker-strip">
            <span class="sticker-chip">🎀 blush ribbon</span>
            <span class="sticker-chip">🎗️ soft memory</span>
            <span class="sticker-chip">🪡 tiny keepsake</span>
            <span class="sticker-chip">💗 simple mood</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_view_mode_buttons():
    """Render interactive buttons to switch between year and month views."""
    if "calendar_view_mode" not in st.session_state:
        st.session_state["calendar_view_mode"] = "full year"

    active_mode = st.session_state["calendar_view_mode"]
    left_column, right_column = st.columns(2)
    with left_column:
        full_year_button_type = "primary" if active_mode == "full year" else "secondary"
        if st.button(
            "full year",
            key="view_full_year",
            type=full_year_button_type,
            use_container_width=True,
        ):
            st.session_state["calendar_view_mode"] = "full year"
            st.rerun()
    with right_column:
        this_month_button_type = (
            "primary" if active_mode == "this month" else "secondary"
        )
        if st.button(
            "this month",
            key="view_this_month",
            type=this_month_button_type,
            use_container_width=True,
        ):
            st.session_state["calendar_view_mode"] = "this month"
            st.rerun()

    return st.session_state["calendar_view_mode"]


def initialize_upload_session_state(users):
    """Initialize upload form state variables used for reset behavior."""
    if "pending_upload_reset" not in st.session_state:
        st.session_state["pending_upload_reset"] = False

    if "upload_uploader_counter" not in st.session_state:
        st.session_state["upload_uploader_counter"] = 0

    if st.session_state["pending_upload_reset"]:
        st.session_state["upload_user"] = "Mama" if "Mama" in users else users[0]
        st.session_state["upload_date"] = date.today()
        st.session_state["upload_caption"] = ""
        st.session_state["upload_uploader_counter"] += 1
        st.session_state["pending_upload_reset"] = False

    if "upload_user" not in st.session_state:
        st.session_state["upload_user"] = "Mama" if "Mama" in users else users[0]

    if "upload_date" not in st.session_state:
        st.session_state["upload_date"] = date.today()

    if "upload_caption" not in st.session_state:
        st.session_state["upload_caption"] = ""


def reset_upload_fields():
    """Clear upload form fields after successful save."""
    st.session_state["pending_upload_reset"] = True


def render_selected_photo_preview():
    """Render enlarged selected photo and show caption only here."""
    selected_path = st.session_state.get("selected_photo_path", "")
    if not selected_path:
        return

    photo_path = Path(selected_path)
    if not photo_path.exists():
        return

    st.subheader("Selected Photo")
    st.image(str(photo_path), width=900)

    selected_caption = st.session_state.get("selected_photo_caption", "").strip()
    if selected_caption:
        st.caption(selected_caption)

    if st.button("Close enlarged photo", key="close_selected_photo"):
        st.session_state["selected_photo_path"] = ""
        st.session_state["selected_photo_caption"] = ""
        st.rerun()


def load_clickable_image_source(photo_path):
    """Load an image file into a NumPy array for click detection."""
    image = Image.open(photo_path).convert("RGB")
    return np.array(image)


# This function draws one month as a visual calendar.
def render_month_calendar(entries, year_value, month_value, selected_user_filter):
    """Render a month with date labels and optional photo previews."""
    month_name = calendar.month_name[month_value]
    st.subheader(f"{month_name} {year_value}")

    week_day_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    columns = st.columns(7)
    for index, week_day_name in enumerate(week_day_labels):
        columns[index].markdown(f"**{week_day_name}**")

    month_weeks = calendar.monthcalendar(year_value, month_value)
    for week in month_weeks:
        week_columns = st.columns(7)
        for index, day_number in enumerate(week):
            with week_columns[index]:
                if day_number == 0:
                    st.write("")
                    continue

                day_date = date(year_value, month_value, day_number)
                st.markdown(f"**{day_number}**")

                entry = get_entry_for_day(entries, day_date, selected_user_filter)
                if entry is None:
                    continue

                photo_path = Path(entry["photo_path"])
                if photo_path.exists():
                    image_click_key = (
                        f"image_click_{entry.get('date','')}_{entry.get('user','')}_{month_value}_{day_number}"
                    )
                    image_source = load_clickable_image_source(photo_path)
                    clicked_data = streamlit_image_coordinates(
                        image_source,
                        key=image_click_key,
                        use_column_width=True,
                    )
                    if clicked_data is not None:
                        st.session_state["selected_photo_path"] = str(photo_path)
                        st.session_state["selected_photo_caption"] = entry.get(
                            "caption", ""
                        )
                        st.rerun()
                else:
                    st.caption("Photo missing")


# This function adds a second contributor user.
def add_contributor_user(new_user_name):
    """Add a new user to the contributors list if valid."""
    clean_name = new_user_name.strip()
    if not clean_name:
        return False, "Please enter a user name."

    safe_name = sanitize_name(clean_name)
    if not safe_name:
        return False, "Please use letters or numbers for the name."

    users = load_users()
    for existing_user in users:
        if existing_user.lower() == clean_name.lower():
            return False, "That user already exists."

    users.append(clean_name)
    save_users(users)
    return True, f"Added contributor: {clean_name}"


def main():
    """Run the Streamlit application."""
    st.set_page_config(page_title="Daily Photo Calendar", layout="wide")
    ensure_project_files_exist()
    theme_options = [
        "Soft Blush (Minimal)",
        "Cream Journal",
        "Dusty Rose",
        "Coquette Chic",
        "Editorial Modern",
    ]
    selected_theme = st.sidebar.selectbox("Font + button style", theme_options)
    apply_visual_theme(selected_theme)
    render_reference_style_header()
    render_sticker_strip()
    selected_view_mode = render_view_mode_buttons()

    entries = load_entries()
    users = load_users()
    initialize_upload_session_state(users)

    st.sidebar.header("Upload Photo")
    selected_user = st.sidebar.selectbox("Who is uploading?", users, key="upload_user")
    selected_date = st.sidebar.date_input("Date", key="upload_date")
    caption_text = st.sidebar.text_input(
        "Caption (optional)",
        key="upload_caption",
        placeholder="Write a short memory...",
    )
    uploaded_file = st.sidebar.file_uploader(
        "Choose a photo",
        type=["jpg", "jpeg", "png", "webp"],
        help="The app compresses this image and auto-detects portrait/landscape.",
        key=f"upload_file_{st.session_state['upload_uploader_counter']}",
    )

    if st.sidebar.button("Save photo"):
        if uploaded_file is None:
            st.sidebar.error("Please choose a photo first.")
        else:
            was_saved, message_text = add_entry_if_allowed(
                selected_date, selected_user, uploaded_file, caption_text
            )
            if was_saved:
                st.sidebar.success(message_text)
                reset_upload_fields()
                st.rerun()
            else:
                st.sidebar.error(message_text)

    st.sidebar.divider()
    st.sidebar.header("Add Contributor")
    new_user_name = st.sidebar.text_input(
        "New contributor name",
        placeholder="Example: Alex",
    )
    if st.sidebar.button("Add user"):
        was_added, add_message = add_contributor_user(new_user_name)
        if was_added:
            st.sidebar.success(add_message)
            st.rerun()
        else:
            st.sidebar.error(add_message)

    st.sidebar.divider()
    st.sidebar.header("Delete Photo")
    delete_user = st.sidebar.selectbox("Who to delete for?", users, key="delete_user")
    delete_date = st.sidebar.date_input(
        "Date to delete",
        value=date.today(),
        key="delete_date",
    )
    confirm_delete = st.sidebar.checkbox(
        "I understand this cannot be undone",
        key="confirm_delete_checkbox",
    )
    if st.sidebar.button("Delete photo"):
        if not confirm_delete:
            st.sidebar.error("Please tick the confirmation box first.")
        else:
            was_deleted, delete_message = delete_entry_for_user_and_date(
                delete_date, delete_user
            )
            if was_deleted:
                st.sidebar.success(delete_message)
                st.rerun()
            else:
                st.sidebar.error(delete_message)

    st.sidebar.divider()
    st.sidebar.header("Calendar View")
    user_filter_options = ["All users"] + users
    selected_user_filter = st.sidebar.selectbox("Show photos for", user_filter_options)

    available_years = get_available_years(entries)
    default_year = date.today().year
    if default_year not in available_years:
        default_year = available_years[-1]
    selected_year = st.sidebar.selectbox(
        "Year",
        options=available_years,
        index=available_years.index(default_year),
    )

    st.markdown(
        f'<p class="calendar-note">Showing photo calendar for <b>{selected_year}</b></p>',
        unsafe_allow_html=True,
    )

    month_values_to_render = list(range(1, 13))
    if selected_view_mode == "this month":
        month_values_to_render = [date.today().month]

    for month_value in month_values_to_render:
        render_month_calendar(entries, selected_year, month_value, selected_user_filter)
        st.divider()

    render_selected_photo_preview()


if __name__ == "__main__":
    main()

