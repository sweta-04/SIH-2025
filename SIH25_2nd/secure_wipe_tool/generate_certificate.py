import json
import os
from datetime import datetime
import drive_info
import cert_utils

def create_certificate_for_drive(drive_path, wipe_details):
    os.makedirs("keys", exist_ok=True)
    os.makedirs("certs", exist_ok=True)

    if not os.path.exists("keys/private_key.pem"):
        print("Generating keys...")
        cert_utils.generate_keys()
    
    print("Fetching drive information and creating certificate...")
    cert_data = drive_info.create_comprehensive_certificate(drive_path, wipe_details)
    
    print("Signing certificate...")
    signed_cert = cert_utils.sign_certificate(cert_data)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    serial = cert_data.get('serial_number', 'UNKNOWN')
    cert_filename = f"certs/wipe_cert_{serial}_{timestamp}.json"
    with open(cert_filename, "w") as f:
        json.dump(signed_cert, f, indent=2)
    
    print(f"Certificate saved: {cert_filename}")
    
    print("Anchoring certificate on dummy blockchain...")
    anchor_info = cert_utils.anchor_to_blockchain(signed_cert["certificate_hash"])
    print(f"Blockchain anchor tx id: {anchor_info['tx_id']}")

    return cert_filename

if __name__ == "__main__":
    wipe_details = {
        "wipe_method": "DoD 5220.22-M (3-pass overwrite)",
        "passes": 3,
        "wipe_status": "Completed Successfully",
        "start_time": "2025-09-12 10:00:00",
        "end_time": "2025-09-12 12:30:00"
    }
    drive_path = input("Enter the drive path (e.g. /dev/sda, C:): ").strip()
    create_certificate_for_drive(drive_path, wipe_details)
