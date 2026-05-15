def analyze_metadata(metadata):
    flags = []

    # 🔹 Missing metadata
    if "Author" not in metadata or metadata.get("Author") in ["None", ""]:
        flags.append("⚠️ Missing author information")

    # 🔹 No metadata at all
    if "Warning" in metadata and "No metadata" in metadata["Warning"]:
        flags.append("⚠️ Metadata may have been removed")

    # 🔹 Timestamp anomaly
    if metadata.get("CreationDate") == metadata.get("ModDate"):
        flags.append("⚠️ Created and modified at same time (Possibly Auto-Generated)")

    # 🔹 No text
    if metadata.get("Has Text") == "No (possibly scanned)":
        flags.append("⚠️ No readable text (scanned or hidden content)")

    # 🔹 Encryption
    if metadata.get("Encrypted") is True:
        flags.append("🔒 File is encrypted")

    # 🔹 Embedded object issue
    if "Extracted Images" in metadata and metadata["Extracted Images"] == 0:
        flags.append("⚠️ No extractable embedded objects found")

    # 🔹 Errors
    if "Error" in metadata:
        flags.append(f"❌ Error detected: {metadata['Error']}")

    return flags