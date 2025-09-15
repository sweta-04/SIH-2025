import json
import hashlib
import base64
import secrets
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.serialization import load_pem_private_key, load_pem_public_key
from cryptography.exceptions import InvalidSignature

# Generate RSA key pair and save to files
def generate_keys(private_key_path="keys/private_key.pem", public_key_path="keys/public_key.pem"):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    # Save private key
    with open(private_key_path, "wb") as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))
    print(f"Private key saved to {private_key_path}")
    # Save public key
    with open(public_key_path, "wb") as f:
        f.write(private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ))
    print(f"Public key saved to {public_key_path}")

# Calculate SHA-256 hash of the certificate dictionary (excluding hash and signature)
def calculate_certificate_hash(certificate_dict):
    stripped = {k: v for k, v in certificate_dict.items() if k not in ["certificate_hash", "signature"]}
    cert_str = json.dumps(stripped, sort_keys=True)
    return hashlib.sha256(cert_str.encode("utf-8")).hexdigest()

# Sign the certificate hash using the private key
def sign_certificate(certificate_dict, private_key_path="keys/private_key.pem"):
    # Calculate hash
    cert_hash = calculate_certificate_hash(certificate_dict)
    certificate_dict["certificate_hash"] = cert_hash
    
    # Load private key
    with open(private_key_path, "rb") as f:
        private_key = load_pem_private_key(f.read(), password=None)
    
    # Sign the hash
    signature = private_key.sign(
        cert_hash.encode("utf-8"),
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )
    # Encode signature to base64 for JSON storage
    signature_b64 = base64.b64encode(signature).decode("utf-8")
    certificate_dict["signature"] = signature_b64
    return certificate_dict

# Verify the certificate signature and check blockchain anchor
def verify_certificate_signature(public_key_path, certificate_dict, blockchain_anchor_path="blockchain_anchor.json"):
    # Extract signature and hash
    signature_b64 = certificate_dict.get("signature")
    cert_hash = certificate_dict.get("certificate_hash")
    if not signature_b64 or not cert_hash:
        print("Certificate missing signature or hash!")
        return False
    
    # Recalculate hash and check tampering
    recalculated_hash = calculate_certificate_hash(certificate_dict)
    if recalculated_hash != cert_hash:
        print("Certificate hash mismatch! Data tampered.")
        return False
    
    # Verify signature
    with open(public_key_path, "rb") as f:
        public_key = load_pem_public_key(f.read())
    try:
        signature = base64.b64decode(signature_b64)
        public_key.verify(
            signature,
            cert_hash.encode("utf-8"),
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
            hashes.SHA256()
        )
    except InvalidSignature:
        print("Signature verification failed! Possible forgery.")
        return False
    
    # Check blockchain anchor (dummy)
    try:
        with open(blockchain_anchor_path, "r") as f:
            anchors = json.load(f)
    except Exception:
        anchors = []
    found = any(anchor["certificate_hash"] == cert_hash for anchor in anchors)
    if not found:
        print("Certificate hash not found in blockchain anchor ledger!")
        return False
    
    return True

# Dummy blockchain anchoring by adding certificate_hash and random tx_id to JSON file
def anchor_to_blockchain(certificate_hash, blockchain_anchor_path="blockchain_anchor.json"):
    anchor_entry = {
        "certificate_hash": certificate_hash,
        "timestamp": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tx_id": "0x" + secrets.token_hex(12)  # random 24 hex char string simulating tx id
    }
    try:
        with open(blockchain_anchor_path, "r") as f:
            anchors = json.load(f)
    except Exception:
        anchors = []
    anchors.append(anchor_entry)
    with open(blockchain_anchor_path, "w") as f:
        json.dump(anchors, f, indent=2)
    print(f"Anchored certificate hash {certificate_hash} at tx {anchor_entry['tx_id']}")
    return anchor_entry
