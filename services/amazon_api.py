from datetime import datetime, timedelta
import os
import base64
import random
import json
from pathlib import Path

# Saudi Arabia Marketplace ID
MARKETPLACE_SA = 'A17E79C6D8DWNP'


def fetch_orders(days_back=30):
    """
    Fetch orders from Amazon SP-API.

    Args:
        days_back: Number of days to look back for orders (default: 30)

    Returns:
        List of order dictionaries with parsed data

    Raises:
        ValueError: If no credentials are configured
    """
    from services.credential_manager import load_credentials
    
    stored_creds = load_credentials()
    
    if not stored_creds:
        raise ValueError('No credentials configured for fetching orders')
    
    try:
        from sp_api.api import Orders
        from sp_api.base import Marketplaces

        credentials = {
            'refresh_token': stored_creds.get('refresh_token'),
            'lwa_app_id': stored_creds.get('lwa_app_id'),
            'lwa_client_secret': stored_creds.get('lwa_client_secret'),
            'aws_access_key': stored_creds.get('aws_access_key'),
            'aws_secret_key': stored_creds.get('aws_secret_key'),
            'role_arn': stored_creds.get('role_arn'),
        }

        # Marketplace mapping - Saudi Arabia uses special handling
        marketplace_map = {
            'ATVPDKIKX0DER': Marketplaces.US,
            'A1F83G8C2ARO7P': Marketplaces.UK,
            'A1PA6795UKMFR9': Marketplaces.DE,
            'A2VIGQ35RCS4UG': Marketplaces.AE,  # UAE
            'A17E79C6D8DWNP': Marketplaces.AE,  # Saudi Arabia (uses AE endpoint)
        }
        marketplace_id = stored_creds.get('marketplace_id', 'A17E79C6D8DWNP')
        marketplace = marketplace_map.get(marketplace_id, Marketplaces.AE)

        orders_api = Orders(credentials=credentials, marketplace=marketplace)
        created_after = (datetime.utcnow() - timedelta(days=days_back)).isoformat()

        response = orders_api.get_orders(
            CreatedAfter=created_after,
            MarketplaceIds=[marketplace_id]
        )

        orders = response.payload.get('Orders', [])
        parsed_orders = []

        for order in orders:
            parsed = parse_order(order)
            # Fetch additional order details including address and buyer info
            try:
                order_details = orders_api.get_order(parsed['order_id'])
                if order_details.payload:
                    detail = order_details.payload
                    shipping_address = detail.get('ShippingAddress', {})
                    parsed['customer_name'] = shipping_address.get('Name', detail.get('BuyerName', 'N/A'))
                    parsed['ship_address'] = shipping_address.get('AddressLine1', 'N/A')
                    parsed['ship_city'] = shipping_address.get('City', 'N/A')
                    parsed['ship_state'] = shipping_address.get('StateOrRegion', 'N/A')
                    parsed['ship_postal'] = shipping_address.get('PostalCode', 'N/A')
                    parsed['ship_country'] = shipping_address.get('CountryCode', 'SA')
                    parsed['buyer_email'] = detail.get('BuyerEmail', 'N/A')
            except Exception:
                pass  # Use defaults if detail fetch fails

            # Check invoice status using the invoices API
            parsed['invoice_status'] = get_invoice_status(parsed['order_id'], credentials, marketplace)
            parsed_orders.append(parsed)

        return parsed_orders
    
    except Exception as e:
        print(f"Error fetching orders: {e}")
        raise ValueError(f'Failed to fetch orders from Amazon: {str(e)}')


def get_invoice_status(order_id, credentials=None, marketplace=None):
    """
    Check if an invoice has been uploaded for an order.

    Args:
        order_id: The Amazon order ID
        credentials: SP-API credentials dict
        marketplace: Marketplace enum

    Returns:
        str: 'Uploaded' or 'No Invoice'
    """
    # If credentials not provided, we can't check real API, so assume no invoice
    if credentials is None:
        return 'No Invoice'
    
    try:
        from sp_api.api import Invoices
        from sp_api.base import Marketplaces

        if marketplace is None:
            marketplace = Marketplaces.AE

        invoices_api = Invoices(credentials=credentials, marketplace=marketplace)

        # Check for existing invoices for this order
        response = invoices_api.get_invoices(
            orderId=order_id,
            marketplaceId=order_id.split('-')[0]  # Extract marketplace from order ID prefix
        )

        invoices = response.payload.get('invoices', [])
        if invoices and len(invoices) > 0:
            return 'Uploaded'
        return 'No Invoice'

    except Exception as e:
        # If API call fails, assume no invoice (safer default)
        print(f"Error checking invoice status for {order_id}: {e}")
        return 'No Invoice'


def parse_order(order):
    """Parse raw order data into a clean format for display."""
    shipping_address = order.get('ShippingAddress', {})
    order_total = order.get('OrderTotal', {})

    return {
        'order_id': order.get('AmazonOrderId', 'N/A'),
        'purchase_date': format_date(order.get('PurchaseDate')),
        'status': order.get('OrderStatus', 'N/A'),
        'total_amount': order_total.get('Amount', '0.00'),
        'currency': order_total.get('CurrencyCode', 'SAR'),
        'items_count': order.get('NumberOfItemsShipped', 0) + order.get('NumberOfItemsUnshipped', 0),
        'fulfillment_channel': order.get('FulfillmentChannel', 'N/A'),
        'customer_name': shipping_address.get('Name', order.get('BuyerName', 'N/A')),
        'ship_address': shipping_address.get('AddressLine1', 'N/A'),
        'ship_city': shipping_address.get('City', 'N/A'),
        'ship_state': shipping_address.get('StateOrRegion', 'N/A'),
        'ship_postal': shipping_address.get('PostalCode', 'N/A'),
        'ship_country': shipping_address.get('CountryCode', 'SA'),
        'buyer_email': order.get('BuyerEmail', 'N/A'),
        'invoice_status': 'No Invoice',  # Default, will be updated by fetch_orders
    }


def format_date(date_string):
    """Format ISO date string to readable format."""
    if not date_string:
        return 'N/A'
    try:
        dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d %H:%M')
    except (ValueError, AttributeError):
        return date_string


def upload_invoice_to_amazon(order_id, pdf_bytes, order_data=None):
    """
    Upload an invoice PDF to Amazon seller account.

    Args:
        order_id: The Amazon order ID
        pdf_bytes: The PDF file content as bytes
        order_data: Optional order data dictionary for invoice metadata

    Returns:
        dict: Result of the upload operation
    """
    import time
    import requests
    from services.credential_manager import load_credentials

    # Load credentials
    stored_creds = load_credentials()

    if not stored_creds:
        return {
            'success': False,
            'message': 'No credentials configured for invoice upload',
            'order_id': order_id
        }

    # Import sp_api for real API calls
    from sp_api.api import Feeds
    from sp_api.base import Marketplaces

    credentials = {
        'refresh_token': stored_creds.get('refresh_token'),
        'lwa_app_id': stored_creds.get('lwa_app_id'),
        'lwa_client_secret': stored_creds.get('lwa_client_secret'),
        'aws_access_key': stored_creds.get('aws_access_key'),
        'aws_secret_key': stored_creds.get('aws_secret_key'),
        'role_arn': stored_creds.get('role_arn'),
    }

    # Validate that all required credentials are present
    if not all(credentials.values()):
        return {
            'success': False,
            'message': 'Invalid or incomplete credentials for upload',
            'order_id': order_id
        }

    try:
        feeds_api = Feeds(credentials=credentials, marketplace=Marketplaces.AE)

        # Step 1: Create feed document for PDF upload
        response = feeds_api.create_feed_document(
            contentType='application/pdf'
        )
        feed_document_id = response.payload.get('feedDocumentId')
        upload_url = response.payload.get('url')

        # Step 2: Upload the PDF to the presigned URL
        upload_response = requests.put(
            upload_url,
            data=pdf_bytes,
            headers={'Content-Type': 'application/pdf'}
        )

        if upload_response.status_code != 200:
            return {
                'success': False,
                'message': f'Failed to upload PDF: {upload_response.status_code}',
                'order_id': order_id
            }

        # Step 3: Create invoice metadata XML
        invoice_xml = create_invoice_feed_xml(order_id, order_data, feed_document_id)

        # Step 4: Create feed document for XML metadata
        xml_response = feeds_api.create_feed_document(
            contentType='text/xml; charset=UTF-8'
        )
        xml_document_id = xml_response.payload.get('feedDocumentId')
        xml_upload_url = xml_response.payload.get('url')

        # Step 5: Upload the XML metadata
        xml_upload_response = requests.put(
            xml_upload_url,
            data=invoice_xml.encode('utf-8'),
            headers={'Content-Type': 'text/xml; charset=UTF-8'}
        )

        if xml_upload_response.status_code != 200:
            return {
                'success': False,
                'message': f'Failed to upload invoice metadata: {xml_upload_response.status_code}',
                'order_id': order_id
            }

        # Step 6: Create the feed to submit the invoice
        feed_response = feeds_api.create_feed(
            feedType='UPLOAD_VAT_INVOICE',
            marketplaceIds=[MARKETPLACE_SA],
            inputFeedDocumentId=xml_document_id
        )

        feed_id = feed_response.payload.get('feedId')

        return {
            'success': True,
            'message': f'Invoice submitted successfully. Feed ID: {feed_id}',
            'order_id': order_id,
            'feed_id': feed_id
        }

    except Exception as e:
        return {
            'success': False,
            'message': str(e),
            'order_id': order_id
        }


def create_invoice_feed_xml(order_id, order_data=None, document_id=None):
    """
    Create XML feed for invoice upload to Amazon.

    Args:
        order_id: The Amazon order ID
        order_data: Order details dictionary
        document_id: The feed document ID for the PDF

    Returns:
        str: XML content for the invoice feed
    """
    from datetime import datetime
    import os

    # Get seller info from environment
    seller_name = os.getenv('SELLER_NAME', 'Seller')
    seller_vat = os.getenv('SELLER_VAT_NUMBER', '')

    # Extract order details
    if order_data:
        total_amount = order_data.get('total_amount', '0.00')
        currency = order_data.get('currency', 'SAR')
        purchase_date = order_data.get('purchase_date', datetime.now().strftime('%Y-%m-%d'))
    else:
        total_amount = '0.00'
        currency = 'SAR'
        purchase_date = datetime.now().strftime('%Y-%m-%d')

    # Format date for XML
    if ' ' in purchase_date:
        invoice_date = purchase_date.split(' ')[0]
    else:
        invoice_date = purchase_date

    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<AmazonEnvelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="amzn-envelope.xsd">
    <Header>
        <DocumentVersion>1.01</DocumentVersion>
        <MerchantIdentifier>{seller_name}</MerchantIdentifier>
    </Header>
    <MessageType>InvoiceConfirmation</MessageType>
    <Message>
        <MessageID>1</MessageID>
        <InvoiceConfirmation>
            <AmazonOrderID>{order_id}</AmazonOrderID>
            <InvoiceNumber>{order_id}</InvoiceNumber>
            <InvoiceDate>{invoice_date}</InvoiceDate>
            <InvoiceTotalAmount>{total_amount}</InvoiceTotalAmount>
            <InvoiceTotalCurrencyCode>{currency}</InvoiceTotalCurrencyCode>
            <TaxRegistrationNumber>{seller_vat}</TaxRegistrationNumber>
            <DocumentIdentifier>{document_id}</DocumentIdentifier>
        </InvoiceConfirmation>
    </Message>
</AmazonEnvelope>'''

    return xml
