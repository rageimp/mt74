#!/usr/bin/env python3
"""
Lua File Synchronizer
Encrypts/decrypts game files using AES-256-CBC + zlib.

Handles: .lua, .otmod, .otui — all use the same encryption format.
Uses a single decrypted/ folder that mirrors the project root structure.

Usage:
    python sync_lua.py decrypt     # Decrypt all files into decrypted/
    python sync_lua.py encrypt     # Encrypt decrypted/ files back to their originals
"""
import os
import sys
import zlib
from Crypto.Cipher import AES

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# Global AES-256 key
KEY = bytes.fromhex("7C1567ED5B0E04C28EDD8C9BECC268A7EAD870EE61D8AEBBB33FF1DD3826D0A3")

# Single decrypted mirror folder
DECRYPTED_DIR = "decrypted"

# Paths to exclude when walking the root
EXCLUDE_DIRS = {DECRYPTED_DIR, ".venv", ".git", "__pycache__"}

# File extensions to process
EXTENSIONS = {".lua", ".otmod", ".otui"}


# ============================================================
# Helpers
# ============================================================

def pkcs7_pad(data, block_size=16):
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len]) * pad_len


def pkcs7_unpad(data):
    if not data:
        return data
    pad_len = data[-1]
    if 1 <= pad_len <= 16 and data[-pad_len:] == bytes([pad_len]) * pad_len:
        return data[:-pad_len]
    return data


# ============================================================
# Decryption
# ============================================================

def decrypt_init(data):
    """Decrypt init.lua: 48B header {key[:16] + IV + key[16:]}, then ciphertext."""
    if len(data) < 48:
        return None
    iv = data[16:32]
    ct = data[48:]
    rem = len(ct) % 16
    if rem:
        ct = ct[:-rem]
    cipher = AES.new(KEY, AES.MODE_CBC, iv=iv)
    pt = cipher.decrypt(ct)
    pt = pkcs7_unpad(pt)
    try:
        return zlib.decompress(pt)
    except zlib.error:
        return None


def decrypt_standard(data):
    """Decrypt standard files: first 16B = IV, rest = AES-256-CBC -> zlib."""
    if len(data) < 16:
        return None
    iv = data[:16]
    ct = data[16:]
    rem = len(ct) % 16
    if rem:
        ct = ct[:-rem]
    cipher = AES.new(KEY, AES.MODE_CBC, iv=iv)
    pt = cipher.decrypt(ct)
    pt = pkcs7_unpad(pt)
    try:
        return zlib.decompress(pt)
    except zlib.error:
        return None


def decrypt_file(data, rel_path):
    """Auto-detect format and decrypt."""
    if rel_path == "init.lua":
        return decrypt_init(data)
    return decrypt_standard(data)


# ============================================================
# Encryption
# ============================================================

def encrypt_init(plaintext):
    """Encrypt plaintext into init.lua format: 48B header + AES-256-CBC(zlib(plaintext))."""
    compressed = zlib.compress(plaintext)
    padded = pkcs7_pad(compressed)
    iv = os.urandom(16)
    cipher = AES.new(KEY, AES.MODE_CBC, iv=iv)
    ct = cipher.encrypt(padded)
    return KEY[:16] + iv + KEY[16:] + ct


def encrypt_standard(plaintext):
    """Encrypt plaintext into standard format: random IV + AES-256-CBC(zlib(plaintext))."""
    compressed = zlib.compress(plaintext)
    padded = pkcs7_pad(compressed)
    iv = os.urandom(16)
    cipher = AES.new(KEY, AES.MODE_CBC, iv=iv)
    ct = cipher.encrypt(padded)
    return iv + ct


def encrypt_file(plaintext, rel_path):
    """Auto-detect format and encrypt."""
    if rel_path == "init.lua":
        return encrypt_init(plaintext)
    return encrypt_standard(plaintext)


# ============================================================
# Walk helpers
# ============================================================

def should_process(filename):
    _, ext = os.path.splitext(filename)
    return ext.lower() in EXTENSIONS


# ============================================================
# Decrypt all
# ============================================================

def decrypt_all():
    """Decrypt all files from root into decrypted/ preserving structure."""
    dst_root = os.path.join(ROOT_DIR, DECRYPTED_DIR)
    ok = 0
    fail = 0

    for root, dirs, files in os.walk(ROOT_DIR):
        # Skip excluded dirs
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]

        for fn in files:
            if not should_process(fn):
                continue

            src = os.path.join(root, fn)
            rel = os.path.relpath(src, ROOT_DIR)
            dst = os.path.join(dst_root, rel)

            with open(src, 'rb') as f:
                result = decrypt_file(f.read(), rel)

            if result:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as f:
                    f.write(result)
                print(f"\u2705  {rel}  ({len(result)} bytes)")
                ok += 1
            else:
                print(f"\u274c  {rel}")
                fail += 1

    print(f"\nDecrypted: {ok}  Failed: {fail}")


# ============================================================
# Encrypt all
# ============================================================

def encrypt_all():
    """Encrypt all files from decrypted/ back to their original locations."""
    src_root = os.path.join(ROOT_DIR, DECRYPTED_DIR)

    if not os.path.isdir(src_root):
        print(f"Error: '{DECRYPTED_DIR}/' folder not found. Run 'decrypt' first.")
        return

    ok = 0

    for root, dirs, files in os.walk(src_root):
        for fn in files:
            if not should_process(fn):
                continue

            src = os.path.join(root, fn)
            rel = os.path.relpath(src, src_root)
            dst = os.path.join(ROOT_DIR, rel)

            with open(src, 'rb') as f:
                plaintext = f.read()

            result = encrypt_file(plaintext, rel)

            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as f:
                f.write(result)

            print(f"\u2705  {rel}  ({len(result)} bytes)")
            ok += 1

    print(f"\nEncrypted: {ok}")


# ============================================================
# CLI
# ============================================================

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ('decrypt', 'encrypt'):
        print(__doc__)
        sys.exit(1)

    mode = sys.argv[1]
    if mode == 'decrypt':
        decrypt_all()
    else:
        encrypt_all()


if __name__ == '__main__':
    main()
