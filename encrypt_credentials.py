"""
Script to encrypt Amazon credentials from .env file
Credentials will be encrypted and stored securely in .credentials/api_credentials.enc
This encrypted file is SAFE to commit to GitHub - it's secured with your machine key
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from services.credential_manager import save_credentials, has_credentials, delete_credentials

def encrypt_credentials():
    """Load credentials from .env and encrypt them."""
    
    # Load environment variables from .env file
    load_dotenv()
    
    # Check if credentials already exist
    if has_credentials():
        print("⚠️  Encrypted credentials already exist!")
        response = input("Do you want to overwrite them? (yes/no): ").strip().lower()
        if response != 'yes':
            print("Aborted. Existing credentials preserved.")
            return False
        delete_credentials()
        print("Previous credentials deleted.")
    
    # Get credentials from environment variables
    credentials = {
        'lwa_app_id': os.getenv('LWA_APP_ID', '').strip(),
        'lwa_client_secret': os.getenv('LWA_CLIENT_SECRET', '').strip(),
        'refresh_token': os.getenv('SP_API_REFRESH_TOKEN', '').strip(),
        'aws_access_key': os.getenv('AWS_ACCESS_KEY', '').strip(),
        'aws_secret_key': os.getenv('AWS_SECRET_KEY', '').strip(),
        'role_arn': os.getenv('SP_API_ROLE_ARN', '').strip(),
        'marketplace_id': os.getenv('MARKETPLACE_ID', 'A17E79C6D8DWNP').strip(),
        'seller_name': os.getenv('SELLER_NAME', '').strip(),
        'seller_brand': os.getenv('SELLER_BRAND', '').strip(),
        'seller_vat': os.getenv('SELLER_VAT', '').strip(),
        'seller_address': os.getenv('SELLER_ADDRESS', '').strip(),
    }
    
    # Validate that required fields are provided
    required_fields = ['lwa_app_id', 'lwa_client_secret', 'refresh_token', 
                       'aws_access_key', 'aws_secret_key', 'role_arn']
    
    missing = [field for field in required_fields if not credentials[field]]
    
    if missing:
        print(f"❌ Missing required credentials: {', '.join(missing)}")
        print("\nPlease fill in all fields in .env file:")
        for field in missing:
            sample = credentials[field] or '[not set]'
            print(f"  {field}={sample}")
        return False
    
    # Save encrypted credentials
    if save_credentials(credentials):
        print("✅ Credentials encrypted and saved successfully!")
        print("📁 Location: .credentials/api_credentials.enc")
        print("🔒 This file is encrypted with your machine key - safe to store")
        print("\n✓ Ready to use! Start the app with: python app.py")
        return True
    else:
        print("❌ Failed to save encrypted credentials")
        return False

if __name__ == '__main__':
    print("="*50)
    print("Amazon SP-API Credential Encryption")
    print("="*50)
    encrypt_credentials()
