from PyPDF2 import PdfReader
import fitz
import os
from datetime import datetime
from utils.hash_utils import calculate_hashes


# -----------------------------------
# PARSE PDF DATE
# -----------------------------------
def parse_pdf_date(date_str):

    try:

        if date_str.startswith("D:"):
            date_str = date_str[2:]

        date_str = date_str.split("+")[0]

        dt = datetime.strptime(
            date_str[:14],
            "%Y%m%d%H%M%S"
        )

        return dt.strftime(
            "%d %B %Y, %I:%M:%S %p"
        )

    except:

        return date_str


# -----------------------------------
# PDF METADATA EXTRACTION
# -----------------------------------
def extract_pdf_metadata(file_path):

    metadata = {}

    try:

        reader = PdfReader(file_path)

        # -----------------------------------
        # HASHES
        # -----------------------------------
        metadata.update(
            calculate_hashes(file_path)
        )

        metadata["File Size"] = (
            f"{round(os.path.getsize(file_path)/1024,2)} KB"
        )

        metadata["Number of Pages"] = len(reader.pages)

        # -----------------------------------
        # PDF METADATA
        # -----------------------------------
        if reader.metadata:

            for key, value in reader.metadata.items():

                clean_key = key.replace("/", "")

                val = str(value)

                if "Date" in clean_key:
                    val = parse_pdf_date(val)

                metadata[clean_key] = val

        # -----------------------------------
        # TEXT EXTRACTION
        # -----------------------------------
        full_text = ""

        for page in reader.pages:

            try:

                text = page.extract_text()

                if text:
                    full_text += text

            except:

                continue

        metadata["Has Text"] = (
            "Yes" if full_text else "No"
        )

        metadata["Text Preview"] = (
            full_text[:300]
            if full_text
            else "No readable text"
        )

        # -----------------------------------
        # IMAGE EXTRACTION FIX
        # -----------------------------------
        extract_folder = "extracted_objects"

        os.makedirs(extract_folder, exist_ok=True)

        image_count = 0

        # USE FITZ FOR PROPER IMAGE EXTRACTION
        pdf_document = fitz.open(file_path)

        for page_num in range(len(pdf_document)):

            page = pdf_document[page_num]

            image_list = page.get_images(full=True)

            for img_index, img in enumerate(image_list):

                try:

                    xref = img[0]

                    base_image = pdf_document.extract_image(xref)

                    image_bytes = base_image["image"]

                    # -----------------------------------
                    # IMAGE EXTENSION
                    # -----------------------------------
                    ext = base_image["ext"]

                    # FIX JPEG
                    if ext == "jpeg":
                        ext = "jpg"

                    # VALID IMAGE TYPES
                    valid_exts = (
                        "png",
                        "jpg",
                        "jpeg",
                        "webp",
                        "bmp"
                    )

                    # SKIP INVALID TYPES
                    if ext.lower() not in valid_exts:
                        continue

                    # -----------------------------------
                    # IMAGE FILE NAME
                    # -----------------------------------
                    image_filename = (
                        f"pdf_image_{page_num+1}_{img_index+1}.{ext}"
                    )

                    image_path = os.path.join(
                        extract_folder,
                        image_filename
                    )

                    # -----------------------------------
                    # SAVE IMAGE
                    # -----------------------------------
                    with open(image_path, "wb") as img_file:

                        img_file.write(image_bytes)

                    image_count += 1

                except Exception as img_error:

                    print(
                        "Image extraction error:",
                        img_error
                    )

        metadata["Extracted Images"] = image_count

        # -----------------------------------
        # ENCRYPTION STATUS
        # -----------------------------------
        metadata["Encrypted"] = reader.is_encrypted

    except Exception as e:

        metadata["Error"] = str(e)

    return metadata