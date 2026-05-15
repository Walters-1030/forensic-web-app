from flask import Flask, render_template, request, send_from_directory
import os
from werkzeug.utils import secure_filename

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from utils.pdf_metadata import extract_pdf_metadata
from utils.image_metadata import extract_image_metadata
from utils.doc_metadata import extract_doc_metadata

app = Flask(__name__)

# -----------------------------------
# FOLDERS
# -----------------------------------
UPLOAD_FOLDER = "uploads"
EXTRACT_FOLDER = "extracted_objects"
REPORT_FOLDER = "reports"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(EXTRACT_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["EXTRACT_FOLDER"] = EXTRACT_FOLDER
app.config["REPORT_FOLDER"] = REPORT_FOLDER


# -----------------------------------
# JSON SAFE FIX
# -----------------------------------
def make_json_safe(data):

    if isinstance(data, dict):
        return {str(k): make_json_safe(v) for k, v in data.items()}

    elif isinstance(data, list):
        return [make_json_safe(i) for i in data]

    elif isinstance(data, tuple):
        return str(data)

    elif isinstance(data, (str, int, float, bool)) or data is None:
        return data

    else:
        return str(data)


# -----------------------------------
# GENERATE PDF REPORT
# -----------------------------------
def generate_pdf_report(filename, metadata, flags):

    report_path = os.path.join(
        app.config["REPORT_FOLDER"],
        f"{filename}_report.pdf"
    )

    doc = SimpleDocTemplate(report_path)

    styles = getSampleStyleSheet()

    elements = []

    # TITLE
    elements.append(
        Paragraph(
            "Digital Forensics Metadata Report",
            styles['Title']
        )
    )

    elements.append(Spacer(1, 20))

    # FILE NAME
    elements.append(
        Paragraph(
            f"<b>File Name:</b> {filename}",
            styles['BodyText']
        )
    )

    elements.append(Spacer(1, 20))

    # METADATA
    elements.append(
        Paragraph(
            "Metadata Analysis",
            styles['Heading2']
        )
    )

    elements.append(Spacer(1, 10))

    for key, value in metadata.items():

        elements.append(
            Paragraph(
                f"<b>{key}:</b> {value}",
                styles['BodyText']
            )
        )

    elements.append(Spacer(1, 20))

    # FLAGS
    if flags:

        elements.append(
            Paragraph(
                "Flags Detected",
                styles['Heading2']
            )
        )

        elements.append(Spacer(1, 10))

        for flag in flags:

            elements.append(
                Paragraph(
                    f"• {flag}",
                    styles['BodyText']
                )
            )

    # BUILD PDF
    doc.build(elements)

    return report_path


# -----------------------------------
# SERVE EXTRACTED IMAGES
# -----------------------------------
@app.route("/extracted/<filename>")
def extracted_file(filename):

    return send_from_directory(
        app.config["EXTRACT_FOLDER"],
        filename
    )


# -----------------------------------
# DOWNLOAD REPORT
# -----------------------------------
@app.route("/report/<filename>")
def download_report(filename):

    return send_from_directory(
        app.config["REPORT_FOLDER"],
        filename,
        as_attachment=True
    )


# -----------------------------------
# HOME PAGE
# -----------------------------------
@app.route("/")
def index():

    return render_template("index.html")


# -----------------------------------
# FILE UPLOAD
# -----------------------------------
@app.route("/upload", methods=["POST"])
def upload_file():

    file = request.files.get("file")

    if not file or file.filename == "":
        return "No file uploaded"

    # SECURE FILENAME
    filename = secure_filename(file.filename)

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    # SAVE FILE
    file.save(filepath)

    filename_lower = filename.lower()

    metadata = {}
    flags = []
    extracted_images = []
    image_metadata_map = {}

    # -----------------------------------
    # CLEAR OLD EXTRACTED IMAGES
    # -----------------------------------
    for old_file in os.listdir(EXTRACT_FOLDER):

        old_path = os.path.join(EXTRACT_FOLDER, old_file)

        try:

            if os.path.isfile(old_path):
                os.remove(old_path)

        except Exception as e:
            print("Error deleting old file:", e)

    # -----------------------------------
    # PROCESS FILE TYPES
    # -----------------------------------
    try:

        # IMAGE FILES
        if filename_lower.endswith((".jpg", ".jpeg", ".png")):

            metadata, flags = extract_image_metadata(filepath)

        # PDF FILES
        elif filename_lower.endswith(".pdf"):

            metadata = extract_pdf_metadata(filepath)

        # DOCX FILES
        elif filename_lower.endswith(".docx"):

            metadata = extract_doc_metadata(filepath)

        # UNSUPPORTED FILES
        else:

            metadata = {
                "Error": "Unsupported file type"
            }

    except Exception as e:

        metadata = {
            "Error": str(e)
        }

    # -----------------------------------
    # LOAD EXTRACTED IMAGES
    # -----------------------------------
    if os.path.exists(EXTRACT_FOLDER):

        all_files = os.listdir(EXTRACT_FOLDER)

        # ONLY SHOW VALID IMAGE FILES
        valid_extensions = (
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".bmp"
        )

        extracted_images = [

            f for f in all_files

            if f.lower().endswith(valid_extensions)
        ]

        # PROCESS VALID IMAGES ONLY
        for img in extracted_images:

            img_path = os.path.join(EXTRACT_FOLDER, img)

            try:

                img_meta, img_flags = extract_image_metadata(img_path)

                img_meta = make_json_safe(img_meta)
                img_flags = make_json_safe(img_flags)

                image_metadata_map[img] = img_meta

                image_metadata_map[img]["__flags__"] = img_flags

            except Exception as e:

                image_metadata_map[img] = {
                    "Error": str(e)
                }

    # -----------------------------------
    # MAKE JSON SAFE
    # -----------------------------------
    metadata = make_json_safe(metadata)
    flags = make_json_safe(flags)

    # -----------------------------------
    # GENERATE PDF REPORT
    # -----------------------------------
    report_path = generate_pdf_report(
        filename,
        metadata,
        flags
    )

    report_filename = os.path.basename(report_path)

    # -----------------------------------
    # RENDER RESULT PAGE
    # -----------------------------------
    return render_template(

        "result.html",

        filename=filename,

        metadata=metadata,

        flags=flags,

        images=extracted_images,

        image_metadata=image_metadata_map,

        report_file=report_filename
    )


# -----------------------------------
# RUN APP
# -----------------------------------
if __name__ == "__main__":

    print("APP STARTING...")

    app.run(debug=True)