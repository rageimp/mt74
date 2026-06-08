# Lua File Encryption

## Algorithm
- **Cipher**: AES-256-CBC
- **Global key**: `7C1567ED5B0E04C28EDD8C9BECC268A7EAD870EE61D8AEBBB33FF1DD3826D0A3`
- **Pipeline**: AES-256-CBC → PKCS7 padding → zlib compression

## File Formats

### Standard files (`.lua`, `.otmod`, `.otui` — all files except `init.lua`)
```
Bytes 0-15:   IV (random per-file)
Bytes 16+:    ciphertext = AES-256-CBC(key=global_key, iv=file_iv, data=zlib(plaintext))
```

### `init.lua` (special 48-byte header)
```
Bytes 0-15:   key[0:16]   → 7C1567ED5B0E04C28EDD8C9BECC268A7
Bytes 16-31:  IV          → random
Bytes 32-47:  key[16:32]  → EAD870EE61D8AEBBB33FF1DD3826D0A3
Bytes 48+:    ciphertext  → AES-256-CBC(key=global_key, iv=header_iv, data=zlib(plaintext))
```

### Decrypted folder
All decrypted files go into a single `decrypted/` folder that mirrors the project root structure:
```
decrypted/
├── init.lua
├── modules/...
├── mods/...
├── layouts/...
└── data/...
```

## Usage
```bash
python sync_lua.py decrypt     # Decrypt all files into decrypted/
python sync_lua.py encrypt     # Encrypt decrypted/ files back to originals
```
