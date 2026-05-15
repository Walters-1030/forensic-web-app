from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import os
import math
import pytesseract
from datetime import datetime
from collections import Counter

from utils.hash_utils import calculate_hashes

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def format_time(timestamp):
    try:
        return datetime.fromtimestamp(timestamp).strftime("%d %B %Y, %I:%M:%S %p")
    except:
        return str(timestamp)


def convert_to_degrees(value):
    try:
        d, m, s = value
        return float(d) + (float(m) / 60.0) + (float(s) / 3600.0)
    except:
        return None


def get_gps_info(exif_data):
    gps_data = {}

    for key in exif_data:
        tag_name = TAGS.get(key)
        if tag_name == "GPSInfo":
            for t in exif_data[key]:
                sub_tag = GPSTAGS.get(t)
                gps_data[sub_tag] = exif_data[key][t]

    return gps_data


# 🔥 FIXED ENTROPY (FAST + SAFE)
def calculate_entropy(file_path):
    try:
        with open(file_path, 'rb') as f:
            data = f.read()

        if not data:
            return 0.0

        counter = Counter(data)
        total = len(data)

        entropy = -sum(
            (count / total) * math.log2(count / total)
            for count in counter.values()
        )

        return float(round(entropy, 2))

    except:
        return 0.0


def extract_image_metadata(file_path):
    metadata = {}
    flags = []

    try:
        image = Image.open(file_path)

        # 🔹 Basic
        metadata["Format"] = str(image.format)
        metadata["Mode"] = str(image.mode)
        metadata["Size"] = str(image.size)

        metadata["Width"] = int(image.width)
        metadata["Height"] = int(image.height)

        # 🔹 DPI
        dpi = image.info.get("dpi", (None, None))
        metadata["Horizontal DPI"] = dpi[0] if dpi else None
        metadata["Vertical DPI"] = dpi[1] if dpi else None

        # 🔹 Bit depth
        metadata["Bit Depth"] = int(len(image.getbands()) * 8)

        # 🔹 File system
        metadata["File Created"] = format_time(os.path.getctime(file_path))
        metadata["File Modified"] = format_time(os.path.getmtime(file_path))
        metadata["File Size"] = f"{round(os.path.getsize(file_path)/1024,2)} KB"
        metadata["File Name"] = os.path.basename(file_path)

        # 🔹 Hashes
        metadata.update(calculate_hashes(file_path))

        # 🔹 Entropy
        entropy = calculate_entropy(file_path)

        if not isinstance(entropy, (int, float)):
            entropy = 0.0

        metadata["Entropy"] = entropy

        if isinstance(entropy, (int, float)) and entropy > 7:
            flags.append("⚠️ High entropy (possible compression/encryption)")

        # 🔹 EXIF
        exif_data = image._getexif()
        exif_datetime = None

        if exif_data:
            for tag, value in exif_data.items():
                tag_name = TAGS.get(tag, tag)
                metadata[tag_name] = str(value)

                if tag_name == "DateTime":
                    exif_datetime = value

            # 🔹 GPS
            gps_data = get_gps_info(exif_data)

            if gps_data and "GPSLatitude" in gps_data and "GPSLongitude" in gps_data:
                lat = convert_to_degrees(gps_data["GPSLatitude"])
                lon = convert_to_degrees(gps_data["GPSLongitude"])

                if lat is not None and lon is not None:
                    if gps_data.get("GPSLatitudeRef") == "S":
                        lat = -lat
                    if gps_data.get("GPSLongitudeRef") == "W":
                        lon = -lon

                    metadata["GPS Latitude"] = lat
                    metadata["GPS Longitude"] = lon
                    metadata["Google Maps"] = f"https://www.google.com/maps?q={lat},{lon}"
                else:
                    metadata["GPS"] = "Invalid GPS format"
            else:
                metadata["GPS"] = "No GPS data found"

        else:
            metadata["EXIF"] = "No EXIF metadata found"
            flags.append("⚠️ Metadata stripped (possible social media or screenshot)")

        # 🔹 Tampering detection
        try:
            if exif_datetime:
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                exif_time = datetime.strptime(exif_datetime, "%Y:%m:%d %H:%M:%S")

                diff = abs((file_time - exif_time).total_seconds())

                if diff > 60:
                    flags.append("⚠️ File modified after capture (possible tampering)")
        except:
            pass

        # 🔹 OCR
        try:
            text = pytesseract.image_to_string(image)
            metadata["Extracted Text (OCR)"] = text.strip() if text.strip() else "No text found"
        except Exception as e:
            metadata["OCR Error"] = str(e)

    except Exception as e:
        metadata["Error"] = str(e)

    return metadata, flags