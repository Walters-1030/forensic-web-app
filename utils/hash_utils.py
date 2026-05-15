import hashlib

def calculate_hashes(file_path):
    hashes = {
        "MD5": "",
        "SHA1": "",
        "SHA256": ""
    }

    with open(file_path, "rb") as f:
        data = f.read()

        hashes["MD5"] = hashlib.md5(data).hexdigest()
        hashes["SHA1"] = hashlib.sha1(data).hexdigest()
        hashes["SHA256"] = hashlib.sha256(data).hexdigest()

    return hashes