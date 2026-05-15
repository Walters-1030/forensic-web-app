from docx import Document
import os
import zipfile
from datetime import datetime
from utils.hash_utils import calculate_hashes


# -----------------------------------
# FORMAT DATE
# -----------------------------------
def format_date(date_obj):

    try:

        if date_obj:

            return date_obj.strftime(
                "%d %B %Y, %I:%M:%S %p"
            )

        return "Unknown"

    except:

        return str(date_obj)


# -----------------------------------
# DOCX METADATA EXTRACTION
# -----------------------------------
def extract_doc_metadata(file_path):

    metadata = {}

    try:

        # -----------------------------------
        # HASHES
        # -----------------------------------
        hashes = calculate_hashes(file_path)

        metadata.update(hashes)

        # -----------------------------------
        # LOAD DOCUMENT
        # -----------------------------------
        doc = Document(file_path)

        core = doc.core_properties

        # -----------------------------------
        # METADATA
        # -----------------------------------
        metadata["Author"] = (
            core.author if core.author else "Unknown"
        )

        metadata["Created"] = (
            format_date(core.created)
        )

        metadata["Last Modified"] = (
            format_date(core.modified)
        )

        metadata["Title"] = (
            core.title if core.title else "Not set"
        )

        metadata["Subject"] = (
            core.subject if core.subject else "Not set"
        )

        metadata["Keywords"] = (
            core.keywords if core.keywords else "Not set"
        )

        metadata["Category"] = (
            core.category if core.category else "Not set"
        )

        metadata["Comments"] = (
            core.comments if core.comments else "None"
        )

        metadata["Language"] = (
            core.language if core.language else "Unknown"
        )

        # -----------------------------------
        # TEXT EXTRACTION
        # -----------------------------------
        text = "\n".join(

            [para.text for para in doc.paragraphs]

        )

        metadata["Word Count"] = len(text.split())

        metadata["Text Preview"] = (

            text[:300]

            if text

            else "No text found"
        )

        # -----------------------------------
        # IMAGE EXTRACTION FIX
        # -----------------------------------
        extract_folder = "extracted_objects"

        os.makedirs(extract_folder, exist_ok=True)

        image_count = 0

        # VALID IMAGE TYPES
        valid_exts = (
            "png",
            "jpg",
            "jpeg",
            "webp",
            "bmp"
        )

        with zipfile.ZipFile(file_path, 'r') as zip_ref:

            for file in zip_ref.namelist():

                # ONLY MEDIA FILES
                if file.startswith("word/media/"):

                    try:

                        ext = file.split(".")[-1].lower()

                        # FIX JPEG
                        if ext == "jpeg":
                            ext = "jpg"

                        # SKIP INVALID FILES
                        if ext not in valid_exts:
                            continue

                        image_count += 1

                        image_data = zip_ref.read(file)

                        # -----------------------------------
                        # IMAGE NAME
                        # -----------------------------------
                        image_name = (
                            f"doc_image_{image_count}.{ext}"
                        )

                        image_path = os.path.join(
                            extract_folder,
                            image_name
                        )

                        # -----------------------------------
                        # SAVE IMAGE
                        # -----------------------------------
                        with open(image_path, "wb") as img_file:

                            img_file.write(image_data)

                    except Exception as img_error:

                        print(
                            "DOC image extraction error:",
                            img_error
                        )

        metadata["Extracted Images"] = image_count

    except Exception as e:

        metadata["Error"] = str(e)

    return metadata