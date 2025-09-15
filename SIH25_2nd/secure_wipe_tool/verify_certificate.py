import json
from cert_utils import verify_certificate_signature

public_key_path = "keys/public_key.pem"
certificate_path = "certs/wipe_cert_BTNH10720UJR512A_20250913_015214.json"
  # Change as needed
blockchain_anchor_path = "blockchain_anchor.json"

def report_tampering(original_cert, checked_cert):
    tampered = []
    keys = set(original_cert.keys()) | set(checked_cert.keys())
    for k in keys:
        if original_cert.get(k) != checked_cert.get(k):
            tampered.append(k)
    return tampered

def main():
    with open(certificate_path, "r") as f:
        signed_cert = json.load(f)

    with open("certs/wipe_cert_BTNH10720UJR512A_20250913_015214.json", "r") as ref_file:
        original_cert = json.load(ref_file)

    tampered_fields = report_tampering(original_cert, signed_cert)
    if tampered_fields:
        print("Tampering detected in fields:", tampered_fields)
    else:
        print("No specific fields tampered detected.")

    print("\nStarting certificate verification...\n")
    is_valid = verify_certificate_signature(public_key_path, signed_cert, blockchain_anchor_path)

    if is_valid:
        print("\nSignature verification successful: Certificate is genuine and untampered.")
    else:
        print("\nSignature verification failed! Certificate may be forged, altered, or missing anchor.")

if __name__ == "__main__":
    main()
