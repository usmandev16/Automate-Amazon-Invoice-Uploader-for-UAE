# Secure Credential Setup Guide

## Overview
Your Amazon Invoice Generator uses **AES encryption (Fernet)** with machine-specific keys to protect credentials. This means credentials are encrypted and safe even if the database is exposed.

## How Security Works

1. **Encryption Type**: Fernet (symmetric encryption based on AES)
2. **Key Derivation**: PBKDF2 with SHA256 (480,000 iterations)
3. **Machine Binding**: Keys are bound to your machine, making credentials non-transferable
4. **Storage**: Encrypted credentials stored in `.credentials/api_credentials.enc` (safe to commit)

```
.env (plaintext - for development only)
    ↓
encrypt_credentials.py (encrypts)
    ↓
.credentials/api_credentials.enc (encrypted - safe!)
    ↓ (on load)
credential_manager.py (decrypts with machine key)
    ↓
Your App (uses decrypted credentials)
```

## Setup Steps

### Step 1: Fill in Your Credentials
Edit the [.env](.env) file and add your Amazon credentials:

```dotenv
# Your LWA credentials from Amazon Seller Central
LWA_APP_ID=amzn1.application-oa2-client.YOUR_APP_ID
LWA_CLIENT_SECRET=your_actual_lwa_secret

# Your SP-API refresh token (from LWA authorization flow)
SP_API_REFRESH_TOKEN=Atzr|your_actual_refresh_token

# Your AWS IAM credentials (from AWS IAM user with SP-API permissions)
AWS_ACCESS_KEY=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_KEY=your_actual_aws_secret_key

# Your IAM role ARN (for cross-account access if needed)
SP_API_ROLE_ARN=arn:aws:iam::YOUR_ACCOUNT_ID:role/amazon-sp-api-role

# Your seller information
SELLER_NAME=Your Store Name
SELLER_BRAND=Your Brand Name
SELLER_VAT=Your VAT Number
SELLER_ADDRESS=Your Address
```

⚠️ **IMPORTANT**: This application only accepts **real Amazon SP-API credentials**. Test/dummy credentials are not supported.

### Step 2: Encrypt Your Credentials
Run the encryption script:

```powershell
python encrypt_credentials.py
```

You'll see:
```
==================================================
Amazon SP-API Credential Encryption
==================================================
✅ Credentials encrypted and saved successfully!
📁 Location: .credentials/api_credentials.enc
🔒 This file is encrypted with your machine key - safe to store
✓ Ready to use! Start the app with: python app.py
```

### Step 3: Run the App
```powershell
python app.py
```

## Important Security Notes

### ✅ Safe to Commit to GitHub:
- `encrypt_credentials.py` - Safe
- `.credentials/api_credentials.enc` - Safe (encrypted)
- The encryption key is tied to your machine

### ❌ DO NOT Commit to GitHub:
- `.env` - Contains plaintext credentials
- `.credentials/.salt` - Hidden salt file

### Add to .gitignore (already done):
```gitignore
.env
.credentials/
```

## For Deployment (Render, Railway, etc.)

### Option 1: Use Environment Variables (Recommended)
On your hosting platform, set environment variables directly:

```
LWA_APP_ID=your_app_id
LWA_CLIENT_SECRET=your_secret
SP_API_REFRESH_TOKEN=your_token
AWS_ACCESS_KEY=your_key
AWS_SECRET_KEY=your_secret
SP_API_ROLE_ARN=your_arn
MARKETPLACE_ID=ATVPDKIKX0DER
SELLER_NAME=Your Store
```

Then create a startup script to encrypt them:
```bash
python encrypt_credentials.py
python app.py
```

### Option 2: Pre-Encrypt Locally
1. Encrypt credentials locally: `python encrypt_credentials.py`
2. Upload `.credentials/api_credentials.enc` to your server
3. Copy the `.credentials/.salt` file as well
4. Run: `python app.py`

**Note**: This only works if deploying to the same OS/machine type.

## Troubleshooting

### "No credentials found" error
1. Make sure you ran `python encrypt_credentials.py`
2. Check that `.credentials/api_credentials.enc` file exists

### "Invalid credentials" error
1. Verify the values in `.env` are correct
2. Run `python encrypt_credentials.py` again
3. Check Amazon Seller Central for correct values

### Different machine won't decrypt
This is **expected and secure by design**. Machine-binding prevents unauthorized access even if the encrypted file is stolen.

To transfer credentials to another machine:
1. On original machine, note your `.env` values
2. On new machine, create `.env` with same values
3. Run `python encrypt_credentials.py`

## Managing Credentials

### View Current Credentials Status
The app checks this at startup via the `/api/credentials/status` endpoint.

### Change Credentials
1. Edit `.env` file
2. Run `python encrypt_credentials.py` (will ask to overwrite)
3. Restart the app

### Remove Credentials
```powershell
python -c "from services.credential_manager import delete_credentials; delete_credentials()"
```

## Additional Resources

- [Amazon Selling Partner API Documentation](https://developer.amazon.com/docs/sp-api/sp-api-guide.html)
- [Cryptography Library Docs](https://cryptography.io/)
- [PBKDF2 Security](https://en.wikipedia.org/wiki/PBKDF2)
