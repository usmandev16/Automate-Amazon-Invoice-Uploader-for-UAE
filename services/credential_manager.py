"""
Secure Credential Manager for Amazon SP-API.
Handles encrypted storage and retrieval of API credentials.
"""
import os
import json
import base64
import hashlib
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


# Credential storage path
CREDENTIALS_DIR = Path(__file__).parent.parent / '.credentials'
CREDENTIALS_FILE = CREDENTIALS_DIR / 'api_credentials.enc'
SALT_FILE = CREDENTIALS_DIR / '.salt'


def _get_machine_key():
    """Generate a machine-specific key for encryption."""
    # Use a combination of machine-specific identifiers
    machine_id = os.environ.get('COMPUTERNAME', '') + os.environ.get('USERNAME', '')
    # Add a static component for additional security
    static_key = 'AmazonSPAPI_SecureStorage_2024'
    combined = f"{machine_id}_{static_key}"
    return combined.encode()


def _get_or_create_salt():
    """Get existing salt or create a new one."""
    CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)

    if SALT_FILE.exists():
        with open(SALT_FILE, 'rb') as f:
            return f.read()
    else:
        salt = os.urandom(16)
        with open(SALT_FILE, 'wb') as f:
            f.write(salt)
        # Set file as hidden on Windows
        if os.name == 'nt':
            try:
                import ctypes
                ctypes.windll.kernel32.SetFileAttributesW(str(SALT_FILE), 2)  # FILE_ATTRIBUTE_HIDDEN
            except:
                pass
        return salt


def _derive_key(password: bytes, salt: bytes) -> bytes:
    """Derive an encryption key from password and salt."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password))
    return key


def _get_fernet():
    """Get Fernet instance for encryption/decryption."""
    salt = _get_or_create_salt()
    key = _derive_key(_get_machine_key(), salt)
    return Fernet(key)


def save_credentials(credentials: dict) -> bool:
    """
    Save credentials in encrypted form.

    Args:
        credentials: Dictionary containing API credentials

    Returns:
        bool: True if saved successfully
    """
    try:
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)

        fernet = _get_fernet()

        # Convert credentials to JSON and encrypt
        credentials_json = json.dumps(credentials)
        encrypted_data = fernet.encrypt(credentials_json.encode())

        # Save encrypted data
        with open(CREDENTIALS_FILE, 'wb') as f:
            f.write(encrypted_data)

        return True
    except Exception as e:
        print(f"Error saving credentials: {e}")
        return False


def load_credentials() -> dict:
    """
    Load and decrypt stored credentials.

    Returns:
        dict: Decrypted credentials or empty dict if not found
    """
    try:
        if not CREDENTIALS_FILE.exists():
            return {}

        fernet = _get_fernet()

        with open(CREDENTIALS_FILE, 'rb') as f:
            encrypted_data = f.read()

        decrypted_data = fernet.decrypt(encrypted_data)
        credentials = json.loads(decrypted_data.decode())

        return credentials
    except Exception as e:
        print(f"Error loading credentials: {e}")
        return {}


def has_credentials() -> bool:
    """Check if credentials file exists."""
    return CREDENTIALS_FILE.exists()


def delete_credentials() -> bool:
    """Delete stored credentials."""
    try:
        if CREDENTIALS_FILE.exists():
            CREDENTIALS_FILE.unlink()
        return True
    except Exception as e:
        print(f"Error deleting credentials: {e}")
        return False


def validate_credentials(credentials: dict) -> dict:
    """
    Validate that all required credentials are present.

    Args:
        credentials: Dictionary of credentials to validate

    Returns:
        dict: {'valid': bool, 'missing': list of missing fields}
    """
    required_fields = [
        'lwa_app_id',
        'lwa_client_secret',
        'refresh_token',
        'aws_access_key',
        'aws_secret_key',
        'role_arn',
        'marketplace_id',
        'seller_name',
    ]

    missing = []
    for field in required_fields:
        if not credentials.get(field):
            missing.append(field)

    return {
        'valid': len(missing) == 0,
        'missing': missing
    }


def test_api_connection(credentials: dict = None) -> dict:
    """
    Test if the API credentials can successfully connect to Amazon SP-API.
    Requires real Amazon credentials and sp_api to be installed.

    Args:
        credentials: Optional credentials dict, will load from storage if not provided

    Returns:
        dict: {'connected': bool, 'message': str}
    """
    if credentials is None:
        credentials = load_credentials()

    if not credentials:
        return {
            'connected': False,
            'message': 'No credentials found. Please configure Amazon SP-API credentials.'
        }

    # Validate credentials format first
    validation = validate_credentials(credentials)
    if not validation['valid']:
        return {
            'connected': False,
            'message': f"Missing required credentials: {', '.join(validation['missing'])}"
        }

    # sp_api is required - no test mode
    try:
        from sp_api.api import Orders
        from sp_api.base import Marketplaces
    except (ImportError, ModuleNotFoundError):
        return {
            'connected': False,
            'message': 'sp_api library is not installed. Install it with: pip install amazon-sp-api'
        }

    try:
        api_credentials = {
            'refresh_token': credentials.get('refresh_token'),
            'lwa_app_id': credentials.get('lwa_app_id'),
            'lwa_client_secret': credentials.get('lwa_client_secret'),
            'aws_access_key': credentials.get('aws_access_key'),
            'aws_secret_key': credentials.get('aws_secret_key'),
            'role_arn': credentials.get('role_arn'),
        }

        # Map marketplace
        marketplace_id = credentials.get('marketplace_id', 'A17E79C6D8DWNP')
        marketplace_map = {
            'A17E79C6D8DWNP': Marketplaces.AE,  # Saudi Arabia
            'A2VIGQ35RCS4UG': Marketplaces.AE,  # UAE
            'ATVPDKIKX0DER': Marketplaces.US,
            'A1F83G8C2ARO7P': Marketplaces.UK,
        }
        marketplace = marketplace_map.get(marketplace_id, Marketplaces.AE)

        # Try to make a simple API call to verify credentials
        orders_api = Orders(credentials=api_credentials, marketplace=marketplace)
        from datetime import datetime, timedelta
        created_after = (datetime.utcnow() - timedelta(days=1)).isoformat()

        response = orders_api.get_orders(
            CreatedAfter=created_after,
            MarketplaceIds=[marketplace_id]
        )

        # If we get here without exception, connection is successful
        return {
            'connected': True,
            'message': 'Successfully connected to Amazon SP-API'
        }

    except Exception as e:
        error_msg = str(e)
        if 'InvalidSignature' in error_msg:
            return {
                'connected': False,
                'message': 'Invalid AWS credentials or signature'
            }
        elif 'InvalidGrant' in error_msg or 'invalid_grant' in error_msg:
            return {
                'connected': False,
                'message': 'Invalid refresh token - please re-authorize'
            }
        elif 'Unauthorized' in error_msg:
            return {
                'connected': False,
                'message': 'Unauthorized - check LWA credentials'
            }
        else:
            return {
                'connected': False,
                'message': f'Connection failed: {error_msg[:100]}'
            }


def get_credentials_for_api() -> dict:
    """
    Get credentials formatted for SP-API use.
    Also sets environment variables for other parts of the app.

    Returns:
        dict: Credentials in SP-API format
    """
    credentials = load_credentials()

    if not credentials:
        return {}

    # Set environment variables for invoice generator and other services
    os.environ['SELLER_NAME'] = credentials.get('seller_name', '')
    os.environ['SELLER_BRAND'] = credentials.get('seller_brand', '')
    os.environ['SELLER_VAT_NUMBER'] = credentials.get('seller_vat', '')
    os.environ['SELLER_ADDRESS'] = credentials.get('seller_address', '')
    os.environ['MARKETPLACE_ID'] = credentials.get('marketplace_id', 'A17E79C6D8DWNP')

    return {
        'refresh_token': credentials.get('refresh_token'),
        'lwa_app_id': credentials.get('lwa_app_id'),
        'lwa_client_secret': credentials.get('lwa_client_secret'),
        'aws_access_key': credentials.get('aws_access_key'),
        'aws_secret_key': credentials.get('aws_secret_key'),
        'role_arn': credentials.get('role_arn'),
    }
