"""Create Google Slides presentation with slide images and speaker notes (transcripts)."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

# Optional Google deps
try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    import os
    _GOOGLE_AVAILABLE = True
except ImportError:
    _GOOGLE_AVAILABLE = False

# Scopes for Drive (upload, share) and Slides
SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/presentations",
]
# Default slide size in Google Slides (EMU): 10" x 5.625" for 16:9
# 1 inch = 914400 EMU
SLIDE_WIDTH_EMU = 9144000   # 10"
SLIDE_HEIGHT_EMU = 5143500  # 5.625"
# Image: fit within slide with padding, keep aspect ratio (16:9)
IMAGE_WIDTH_EMU = 9144000
IMAGE_HEIGHT_EMU = 5143500


def _get_credentials(
    client_secret_path: Optional[Path] = None,
    credentials_path: Optional[Path] = None,
    token_path: Optional[Path] = None,
) -> "Credentials":
    if not _GOOGLE_AVAILABLE:
        raise RuntimeError("Google API libraries not installed")
    creds = None
    token_path = token_path or Path.home() / ".nlm2gvds_token.json"
    env_creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    credentials_path = credentials_path or (Path(env_creds) if env_creds else None)
    client_secret_path = client_secret_path or (Path.cwd() / "client_secret.json")
    if credentials_path and credentials_path.exists():
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_file(
            str(credentials_path), scopes=SCOPES
        )
        return creds
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not client_secret_path.exists():
                raise FileNotFoundError(
                    f"OAuth client secret not found: {client_secret_path}. "
                    "Download from Google Cloud Console (APIs & Services > Credentials)."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_path), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())
    return creds


def _upload_image_to_drive(
    path: Path,
    drive_service,
    folder_id: Optional[str] = None,
    name: Optional[str] = None,
) -> tuple[str, str]:
    """Upload file to Drive, set sharing to anyone with link, return (file_id, direct_url)."""
    path = Path(path)
    name = name or path.name
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    body = {"name": name}
    if folder_id:
        body["parents"] = [folder_id]
    media = MediaFileUpload(str(path), mimetype=mime, resumable=True)
    f = drive_service.files().create(body=body, media_body=media, fields="id").execute()
    file_id = f["id"]
    drive_service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()
    # Direct image URL for Slides API
    url = f"https://drive.google.com/uc?export=view&id={file_id}"
    return file_id, url


def create_slides_presentation(
    title: str,
    slide_image_paths: List[Path],
    transcripts: List[str],
    *,
    client_secret_path: Optional[Path] = None,
    credentials_path: Optional[Path] = None,
    folder_id: Optional[str] = None,
) -> str:
    """
    Create a Google Slides presentation with one slide per image and transcript as speaker notes.
    Uploads images to Drive and uses their public URLs. Returns the presentation URL.
    """
    if not _GOOGLE_AVAILABLE:
        raise RuntimeError("Install google-api-python-client and google-auth-oauthlib")
    if len(slide_image_paths) != len(transcripts):
        raise ValueError("slide_image_paths and transcripts must have the same length")

    creds = _get_credentials(
        client_secret_path=client_secret_path,
        credentials_path=credentials_path,
    )
    drive_service = build("drive", "v3", credentials=creds)
    slides_service = build("slides", "v1", credentials=creds)

    # Create a folder in Drive for this run (optional)
    if folder_id is None:
        folder_body = {
            "name": f"NLM2GVds - {title}",
            "mimeType": "application/vnd.google-apps.folder",
        }
        folder = drive_service.files().create(body=folder_body, fields="id").execute()
        folder_id = folder["id"]
        drive_service.permissions().create(
            fileId=folder_id, body={"type": "anyone", "role": "reader"}
        ).execute()

    # Upload images and collect URLs
    image_urls: List[str] = []
    for i, p in enumerate(slide_image_paths):
        name = f"slide_{i+1:03d}{Path(p).suffix}"
        try:
            _, url = _upload_image_to_drive(p, drive_service, folder_id=folder_id, name=name)
            image_urls.append(url)
        except Exception as e:
            logger.warning("Failed to upload %s: %s", p, e)
            # Use a placeholder or skip; placeholder to keep slide count in sync
            image_urls.append(
                "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png"
            )

    # Create presentation
    pres = slides_service.presentations().create(
        body={"title": title}
    ).execute()
    presentation_id = pres["presentationId"]

    # Create slides and add images (and notes in a second pass)
    slide_object_ids: List[str] = []
    for i in range(len(image_urls)):
        slide_id = f"slide_{i+1}"
        requests = [
            {
                "createSlide": {
                    "objectId": slide_id,
                    "insertionIndex": i + 1,
                }
            },
            {
                "createImage": {
                    "objectId": f"img_{i+1}",
                    "url": image_urls[i],
                    "elementProperties": {
                        "pageObjectId": slide_id,
                        "size": {
                            "width": {"magnitude": IMAGE_WIDTH_EMU, "unit": "EMU"},
                            "height": {"magnitude": IMAGE_HEIGHT_EMU, "unit": "EMU"},
                        },
                        "transform": {
                            "scaleX": 1,
                            "scaleY": 1,
                            "translateX": 0,
                            "translateY": 0,
                            "unit": "EMU",
                        },
                    },
                }
            },
        ]
        slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={"requests": requests},
        ).execute()
        slide_object_ids.append(slide_id)

    # Remove default blank first slide so our content is first
    pres = slides_service.presentations().get(presentationId=presentation_id).execute()
    slide_pages = [p for p in pres.get("slides", []) if "slideProperties" in p and "notesPageId" in p]
    if len(slide_pages) > len(slide_object_ids):
        default_id = slide_pages[0]["objectId"]
        if default_id not in slide_object_ids:
            slides_service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={"requests": [{"deleteObject": {"objectId": default_id}}]},
            ).execute()

    # Re-fetch after possible delete
    pres = slides_service.presentations().get(presentationId=presentation_id).execute()

    # Add speaker notes: get notes page and speakerNotesObjectId for each slide
    pres = slides_service.presentations().get(presentationId=presentation_id).execute()
    notes_by_slide: dict = {}
    for page in pres.get("slides", []):
        if "slideProperties" in page and "notesPageId" in page["slideProperties"]:
            notes_by_slide[page["objectId"]] = page["slideProperties"]["notesPageId"]

    for idx, slide_id in enumerate(slide_object_ids):
        notes_page_id = notes_by_slide.get(slide_id)
        if not notes_page_id or idx >= len(transcripts):
            continue
        transcript = transcripts[idx]
        if not transcript.strip():
            continue
        # Find notes page in presentation
        notes_page = None
        for p in pres.get("slides", []):
            if p["objectId"] == notes_page_id:
                notes_page = p
                break
        if not notes_page:
            continue
        speaker_notes_id = notes_page.get("notesPage", {}).get("notesProperties", {}).get("speakerNotesObjectId")
        if not speaker_notes_id:
            continue
        try:
            slides_service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={
                    "requests": [
                        {
                            "insertText": {
                                "objectId": speaker_notes_id,
                                "text": transcript,
                                "insertionIndex": 0,
                            }
                        }
                    ]
                },
            ).execute()
        except Exception as e:
            logger.warning("Failed to add speaker notes for slide %s: %s", idx + 1, e)

    return f"https://docs.google.com/presentation/d/{presentation_id}/edit"
