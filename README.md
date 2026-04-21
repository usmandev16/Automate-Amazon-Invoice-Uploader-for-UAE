# Amazon Invoice Uploader

Professional invoice management system for Amazon sellers. Fetch orders from Amazon SP-API, generate PDF invoices, and upload them directly to your Amazon seller account.

## Overview

This application provides a web-based dashboard for Amazon sellers to manage invoices efficiently. It connects directly to Amazon's Selling Partner API (SP-API) to fetch real-time orders and handles invoice generation and uploading with a clean, responsive interface.

## Features

- Fetch orders from Amazon SP-API in real-time
- Generate professional PDF invoices with order details
- Upload invoices directly to Amazon seller account
- Encrypted credential storage with PBKDF2 and Fernet encryption
- Multi-marketplace support (Saudi Arabia, UAE, US, UK)
- Responsive web interface
- RESTful API endpoints
- Secure machine-specific encryption key

## Requirements

- Python 3.7+
- Amazon SP-API credentials (real credentials required)
- Flask
- ReportLab (PDF generation)
- amazon-sp-api library
- cryptography library

## Installation

1. Clone the repository:

```bash
git clone https://github.com/usmandev16/Amazon-Invoice-Uploader-for-UAE.git
cd "Amazon Invoice Uploader"
```

2. Create a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure your Amazon credentials:

```bash
python encrypt_credentials.py
```

This will prompt you to enter your credentials from .env file and encrypt them securely.

## Configuration

Create a .env file with your Amazon SP-API credentials:

```
LWA_APP_ID=amzn1.application-oa2-client.YOUR_APP_ID
LWA_CLIENT_SECRET=your_client_secret
SP_API_REFRESH_TOKEN=your_refresh_token
AWS_ACCESS_KEY=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_KEY=your_aws_secret_key
SP_API_ROLE_ARN=arn:aws:iam::YOUR_ACCOUNT_ID:role/amazon-sp-api-role
MARKETPLACE_ID=A17E79C6D8DWNP
SELLER_NAME=Your Store Name
SELLER_BRAND=Your Brand Name
SELLER_VAT=Your VAT Number
SELLER_ADDRESS=Your Address
```

See CREDENTIALS_SETUP.md for detailed setup instructions.

## Usage

1. Start the Flask development server:

```bash
python app.py
```

2. Open your browser and navigate to:

```
http://localhost:5000
```

3. Click API Settings to configure your Amazon credentials

4. Once connected, you can:
   - View all orders from Amazon
   - Select orders that need invoices
   - Generate and upload invoices
   - Track invoice upload status

## API Endpoints

GET /api/credentials/status
- Check if credentials exist and API connection status
- Returns seller_name, marketplace_id, connection status

GET /api/orders
- Fetch orders from Amazon SP-API
- Returns list of orders with details

POST /api/credentials/save
- Save encrypted credentials
- Requires form data with all credential fields

POST /api/credentials/test
- Test credentials without saving
- Verifies connection to Amazon SP-API

POST /api/invoice/upload
- Upload invoices for selected orders
- Requires order IDs and order data

POST /api/credentials/delete
- Remove stored credentials

## Security

Credentials are encrypted using:

- Encryption: Fernet (AES-128)
- Key Derivation: PBKDF2 with SHA256 (480,000 iterations)
- Machine Binding: Credentials are encrypted with a machine-specific key
- Storage: Encrypted credentials stored in .credentials/api_credentials.enc

This means credentials are safe even if the file is exposed. They can only be decrypted on the machine where they were encrypted.

## Project Structure

```
Amazon-Invoice-Uploader/
├── app.py                    # Flask application and API endpoints
├── services/
│   ├── amazon_api.py        # Amazon SP-API integration
│   ├── credential_manager.py # Secure credential handling
│   ├── invoice_generator.py # PDF invoice generation
│   └── data_parser.py       # Order data parsing
├── templates/
│   └── index.html           # Web interface
├── static/
│   ├── css/
│   │   └── style.css        # Application styling
│   └── js/
│       └── main.js          # Frontend logic
├── encrypt_credentials.py    # Credential encryption helper
├── requirements.txt         # Python dependencies
├── .env.example             # Credentials template
└── CREDENTIALS_SETUP.md     # Setup guide
```

## Required Credentials

This application requires real Amazon SP-API credentials:

1. LWA App ID and Client Secret (from Amazon developer console)
2. SP-API Refresh Token (from LWA authorization flow)
3. AWS IAM credentials (Access Key and Secret Key)
4. IAM Role ARN (for SP-API access)
5. Marketplace ID (Saudi Arabia: A17E79C6D8DWNP, etc.)
6. Seller information (name, VAT, address, brand)

## Supported Marketplaces

- Saudi Arabia (A17E79C6D8DWNP)
- United Arab Emirates (A2VIGQ35RCS4UG)
- United States (ATVPDKIKX0DER)
- United Kingdom (A1F83G8C2ARO7P)

## Troubleshooting

Connection Failed

- Verify all credentials are correct
- Check internet connection
- Ensure Amazon SP-API is accessible
- Verify IAM role has SP-API permissions

Missing Credentials

- Run encrypt_credentials.py to set up credentials
- Check .env file has all required fields
- Ensure credentials are not empty

Invoice Upload Fails

- Verify order IDs are correct
- Check invoice data format
- Ensure Amazon account has invoice upload permissions

## Development

This is a production-ready application. For development:

1. Use real Amazon sandbox credentials when available
2. Never commit credentials to version control
3. Test thoroughly before uploading to production
4. Monitor SP-API usage limits

## License

This project is provided as-is for Amazon sellers.

## Support

For issues or questions:

1. Check CREDENTIALS_SETUP.md for setup guidance
2. Verify all credentials are correct
3. Check Amazon seller forum for SP-API help
4. Review amazon-sp-api documentation

## Contributing

Contributions are welcome. Please:

1. Test changes thoroughly
2. Follow existing code structure
3. Do not commit credentials
4. Update documentation as needed
