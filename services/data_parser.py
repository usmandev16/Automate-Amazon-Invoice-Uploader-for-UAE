"""
Data parser service for handling uploaded order data in various formats.
Supports: XML, JSON, CSV, and PDF (text extraction)
"""
import json
import csv
import io
import re
from datetime import datetime


def parse_uploaded_data(content, data_format='auto'):
    """
    Parse uploaded data and extract order information.

    Args:
        content: Raw bytes content from uploaded file or pasted data
        data_format: Format of the data ('xml', 'json', 'csv', 'pdf', 'auto')

    Returns:
        List of order dictionaries
    """
    # Convert bytes to string if needed
    if isinstance(content, bytes):
        try:
            text_content = content.decode('utf-8')
        except UnicodeDecodeError:
            text_content = content.decode('latin-1')
    else:
        text_content = content

    # Auto-detect format if needed
    if data_format == 'auto':
        data_format = detect_format(text_content)

    # Parse based on format
    if data_format == 'xml':
        return parse_xml(text_content)
    elif data_format == 'json':
        return parse_json(text_content)
    elif data_format == 'csv':
        return parse_csv(text_content)
    elif data_format == 'pdf':
        return parse_pdf(content)
    else:
        raise ValueError(f'Unsupported format: {data_format}')


def detect_format(content):
    """Auto-detect the format of the content."""
    content = content.strip()

    # Remove BOM if present
    if content.startswith('\ufeff'):
        content = content[1:]

    # Check for XML
    if content.startswith('<?xml') or content.startswith('<'):
        return 'xml'

    # Check for JSON
    if content.startswith('{') or content.startswith('['):
        return 'json'

    # Handle different line endings
    content = content.replace('\r\n', '\n').replace('\r', '\n')

    # Get first line for CSV detection
    first_line = content.split('\n')[0] if '\n' in content else content

    # Check for CSV-like patterns (contains delimiters)
    has_comma = ',' in first_line
    has_tab = '\t' in first_line
    has_semicolon = ';' in first_line

    if has_comma or has_tab or has_semicolon:
        return 'csv'

    # Check if it looks like plain text with potential order IDs
    # Pattern for Amazon order IDs: XXX-XXXXXXX-XXXXXXX
    if re.search(r'\d{3}-\d{7}-\d{7}', content):
        return 'csv'  # Treat as CSV and try to parse

    return 'csv'  # Default to CSV


def parse_xml(content):
    """Parse XML formatted order data."""
    import xml.etree.ElementTree as ET

    orders = []
    try:
        root = ET.fromstring(content)

        # Try to find order elements (handle various XML structures)
        order_elements = (
            root.findall('.//Order') or
            root.findall('.//order') or
            root.findall('.//Item') or
            root.findall('.//item') or
            root.findall('.//Record') or
            root.findall('.//record')
        )

        if not order_elements and root.tag.lower() in ['order', 'orders']:
            order_elements = [root] if root.tag.lower() == 'order' else list(root)

        for order_el in order_elements:
            order = extract_order_from_xml_element(order_el)
            if order.get('order_id'):
                orders.append(order)

    except ET.ParseError as e:
        raise ValueError(f'Invalid XML format: {str(e)}')

    if not orders:
        raise ValueError('No orders found in XML data')

    return orders


def extract_order_from_xml_element(element):
    """Extract order data from an XML element."""
    def get_text(el, *tags):
        """Try multiple tag names to find a value."""
        for tag in tags:
            found = el.find(tag) or el.find(tag.lower()) or el.find(tag.upper())
            if found is not None and found.text:
                return found.text.strip()
        return None

    # Try various field name patterns
    order = {
        'order_id': get_text(element, 'OrderId', 'AmazonOrderId', 'order_id', 'id', 'ID'),
        'purchase_date': get_text(element, 'PurchaseDate', 'OrderDate', 'Date', 'purchase_date', 'date'),
        'status': get_text(element, 'OrderStatus', 'Status', 'status') or 'Pending',
        'total_amount': get_text(element, 'OrderTotal', 'Total', 'Amount', 'total_amount', 'total') or '0.00',
        'currency': get_text(element, 'Currency', 'CurrencyCode', 'currency') or 'USD',
        'items_count': int(get_text(element, 'ItemsCount', 'NumberOfItems', 'items_count', 'items') or '1'),
        'fulfillment_channel': get_text(element, 'FulfillmentChannel', 'fulfillment_channel') or 'MFN',
        'customer_name': get_text(element, 'CustomerName', 'BuyerName', 'Name', 'customer_name', 'name') or 'N/A',
        'ship_address': get_text(element, 'ShipAddress', 'Address', 'AddressLine1', 'ship_address', 'address') or 'N/A',
        'ship_city': get_text(element, 'ShipCity', 'City', 'ship_city', 'city') or 'N/A',
        'ship_state': get_text(element, 'ShipState', 'State', 'StateOrRegion', 'ship_state', 'state') or 'N/A',
        'ship_postal': get_text(element, 'ShipPostal', 'PostalCode', 'ZipCode', 'ship_postal', 'postal') or 'N/A',
        'ship_country': get_text(element, 'ShipCountry', 'Country', 'CountryCode', 'ship_country', 'country') or 'US',
        'buyer_email': get_text(element, 'BuyerEmail', 'Email', 'buyer_email', 'email') or 'N/A',
        'invoice_status': normalize_invoice_status(get_text(element, 'InvoiceStatus', 'invoice_status', 'Invoice_Status',
                                   'invoice-status', 'InvoiceUploadStatus', 'Invoice', 'invoice')),
        'seller_name': get_text(element, 'SellerName', 'seller_name', 'Seller_Name', 'StoreName', 'store_name',
                                'Store_Name', 'ShopName', 'shop_name', 'Shop_Name', 'MerchantName', 'merchant_name',
                                'AccountName', 'account_name', 'CompanyName', 'company_name', 'BusinessName',
                                'business_name', 'Seller', 'Store', 'Shop', 'Merchant') or '',
    }

    # Clean up total_amount (extract numeric value)
    if order['total_amount']:
        amount_match = re.search(r'[\d.]+', str(order['total_amount']))
        if amount_match:
            order['total_amount'] = amount_match.group()

    # Format date if present
    if order['purchase_date']:
        order['purchase_date'] = format_date(order['purchase_date'])

    return order


def parse_json(content):
    """Parse JSON formatted order data."""
    orders = []
    try:
        data = json.loads(content)

        # Handle various JSON structures
        if isinstance(data, list):
            order_list = data
        elif isinstance(data, dict):
            # Try to find orders array in common locations
            order_list = (
                data.get('orders') or
                data.get('Orders') or
                data.get('data') or
                data.get('items') or
                data.get('records') or
                [data]  # Single order object
            )
        else:
            raise ValueError('Invalid JSON structure')

        for item in order_list:
            if isinstance(item, dict):
                order = extract_order_from_dict(item)
                if order.get('order_id'):
                    orders.append(order)

    except json.JSONDecodeError as e:
        raise ValueError(f'Invalid JSON format: {str(e)}')

    if not orders:
        raise ValueError('No orders found in JSON data')

    return orders


def safe_int(value, default=1):
    """Safely convert a value to int."""
    if value is None:
        return default
    try:
        # Handle string numbers
        if isinstance(value, str):
            # Remove any non-numeric characters except dots
            cleaned = re.sub(r'[^\d.]', '', value)
            if cleaned:
                return int(float(cleaned))
        return int(value)
    except (ValueError, TypeError):
        return default


def extract_order_from_dict(data):
    """Extract order data from a dictionary."""
    def get_value(d, *keys):
        """Try multiple keys to find a value (case-insensitive, handles spaces/hyphens)."""
        # Normalize keys in the data dict for comparison
        normalized_data = {}
        for k, v in d.items():
            # Normalize: lowercase, replace spaces/hyphens with underscores
            norm_key = k.lower().replace(' ', '_').replace('-', '_')
            normalized_data[norm_key] = v
            # Also store original key mapping
            normalized_data[k] = v

        for key in keys:
            # Try exact match first
            if key in d:
                return d[key]
            # Try normalized version
            norm_key = key.lower().replace(' ', '_').replace('-', '_')
            if norm_key in normalized_data:
                return normalized_data[norm_key]
        return None

    order = {
        'order_id': str(get_value(data, 'order_id', 'OrderId', 'AmazonOrderId', 'amazon-order-id',
                                   'amazon_order_id', 'Amazon Order Id', 'Order ID', 'id', 'ID',
                                   'order-id', 'Order Id', 'Order Number', 'order_number') or ''),
        'purchase_date': str(get_value(data, 'purchase_date', 'PurchaseDate', 'OrderDate', 'date', 'Date',
                                        'purchase-date', 'Purchase Date', 'Order Date', 'order_date',
                                        'Created Date', 'created_date', 'Ship Date', 'ship_date') or ''),
        'status': str(get_value(data, 'status', 'Status', 'OrderStatus', 'order_status', 'Order Status',
                                 'order-status', 'State') or 'Pending'),
        'total_amount': str(get_value(data, 'total_amount', 'total', 'Total', 'OrderTotal', 'amount', 'Amount',
                                       'order_total', 'Order Total', 'item-price', 'item_price', 'Item Price',
                                       'Price', 'price', 'Grand Total', 'grand_total', 'Subtotal') or '0.00'),
        'currency': str(get_value(data, 'currency', 'Currency', 'CurrencyCode', 'currency_code') or 'SAR'),
        'items_count': safe_int(get_value(data, 'items_count', 'ItemsCount', 'NumberOfItems', 'items',
                                      'quantity', 'Quantity', 'qty', 'Qty', 'number_of_items',
                                      'Number of Items', 'Item Count', 'item_count'), 1),
        'fulfillment_channel': str(get_value(data, 'fulfillment_channel', 'FulfillmentChannel',
                                              'Fulfillment Channel', 'fulfillment', 'Fulfillment',
                                              'sales_channel', 'Sales Channel', 'Channel') or 'MFN'),
        'customer_name': str(get_value(data, 'customer_name', 'CustomerName', 'BuyerName', 'name', 'Name',
                                        'buyer_name', 'Buyer Name', 'recipient_name', 'Recipient Name',
                                        'ship_to_name', 'Ship To Name', 'Recipient', 'Customer') or 'N/A'),
        'ship_address': str(get_value(data, 'ship_address', 'ShipAddress', 'address', 'Address', 'AddressLine1',
                                       'ship_address_1', 'Ship Address 1', 'Address 1', 'address_1',
                                       'ship-address-1', 'Street', 'street', 'Address Line 1') or 'N/A'),
        'ship_city': str(get_value(data, 'ship_city', 'ShipCity', 'city', 'City', 'ship-city',
                                    'Ship City', 'Shipping City') or 'N/A'),
        'ship_state': str(get_value(data, 'ship_state', 'ShipState', 'state', 'State', 'StateOrRegion',
                                     'ship-state', 'Ship State', 'Province', 'province', 'Region',
                                     'Shipping State') or 'N/A'),
        'ship_postal': str(get_value(data, 'ship_postal', 'ShipPostal', 'postal', 'PostalCode', 'ZipCode',
                                      'ship-postal-code', 'Ship Postal Code', 'Zip', 'zip', 'Postal',
                                      'postal_code', 'Zip Code', 'Shipping Postal Code') or 'N/A'),
        'ship_country': str(get_value(data, 'ship_country', 'ShipCountry', 'country', 'Country', 'CountryCode',
                                       'ship-country', 'Ship Country', 'country_code', 'Country Code',
                                       'Shipping Country') or 'SA'),
        'buyer_email': str(get_value(data, 'buyer_email', 'BuyerEmail', 'email', 'Email', 'buyer-email',
                                      'Buyer Email', 'Customer Email', 'customer_email') or 'N/A'),
        'invoice_status': normalize_invoice_status(get_value(data, 'invoice_status', 'InvoiceStatus', 'Invoice Status',
                                         'invoice-status', 'Invoice_Status', 'invoice_upload_status',
                                         'Invoice Upload Status', 'Inv Status', 'inv_status', 'Invoice', 'invoice')),
        'seller_name': str(get_value(data, 'seller_name', 'SellerName', 'Seller Name', 'seller-name', 'Seller_Name',
                                      'store_name', 'StoreName', 'Store Name', 'store-name', 'Store_Name',
                                      'shop_name', 'ShopName', 'Shop Name', 'shop-name', 'Shop_Name',
                                      'merchant_name', 'MerchantName', 'Merchant Name', 'merchant-name',
                                      'account_name', 'AccountName', 'Account Name', 'account-name',
                                      'company_name', 'CompanyName', 'Company Name', 'company-name',
                                      'business_name', 'BusinessName', 'Business Name', 'business-name',
                                      'Seller', 'Store', 'Shop', 'Merchant', 'Company', 'Business') or ''),
    }

    # Clean up total_amount
    if order['total_amount']:
        amount_match = re.search(r'[\d.]+', str(order['total_amount']))
        if amount_match:
            order['total_amount'] = amount_match.group()

    # Format date if present
    if order['purchase_date']:
        order['purchase_date'] = format_date(order['purchase_date'])

    return order


def parse_csv(content):
    """Parse CSV formatted order data (supports comma, tab, and semicolon delimiters)."""
    orders = []
    headers = []

    try:
        # Clean and normalize the content
        content = content.strip()

        # Handle different line endings (Windows, Unix, Mac)
        content = content.replace('\r\n', '\n').replace('\r', '\n')

        # Remove BOM if present
        if content.startswith('\ufeff'):
            content = content[1:]

        # Split into lines for analysis
        lines = [line for line in content.split('\n') if line.strip()]

        if not lines:
            raise ValueError('No data found in CSV')

        # Get first line to detect delimiter
        first_line = lines[0]

        # Count potential delimiters in first line
        tab_count = first_line.count('\t')
        semicolon_count = first_line.count(';')
        comma_count = first_line.count(',')

        # Choose delimiter based on count (highest wins)
        if tab_count > 0 and tab_count >= comma_count and tab_count >= semicolon_count:
            delimiter = '\t'
        elif semicolon_count > comma_count:
            delimiter = ';'
        else:
            delimiter = ','

        # Use StringIO to treat string as file
        csv_file = io.StringIO(content)

        # Try with different quoting options for long strings
        try:
            reader = csv.DictReader(csv_file, delimiter=delimiter, quotechar='"',
                                     doublequote=True, skipinitialspace=True)
            headers = reader.fieldnames or []

            for row in reader:
                # Clean up row values (strip whitespace, handle None)
                cleaned_row = {}
                for k, v in row.items():
                    if k is not None:
                        cleaned_key = str(k).strip()
                        cleaned_value = str(v).strip() if v is not None else ''
                        cleaned_row[cleaned_key] = cleaned_value

                order = extract_order_from_dict(cleaned_row)
                if order.get('order_id'):
                    orders.append(order)
        except csv.Error:
            # Fallback: try manual parsing for difficult CSVs
            csv_file.seek(0)
            orders = parse_csv_manually(content, delimiter)
            if orders:
                return orders

    except csv.Error as e:
        raise ValueError(f'Invalid CSV format: {str(e)}')
    except Exception as e:
        raise ValueError(f'Error parsing CSV: {str(e)}')

    if not orders:
        # Provide helpful error message
        if headers:
            header_preview = ', '.join(str(h) for h in headers[:5])
            raise ValueError(f'No orders found. Expected column like "order_id" or "Amazon Order Id". Found columns: {header_preview}...')
        else:
            raise ValueError('No orders found in CSV data. Make sure the first row contains column headers.')

    return orders


def parse_csv_manually(content, delimiter):
    """Fallback manual CSV parser for difficult formats."""
    orders = []
    lines = content.strip().split('\n')

    if len(lines) < 2:
        return orders

    # Parse header line
    headers = split_csv_line(lines[0], delimiter)

    # Parse data lines
    for line in lines[1:]:
        if not line.strip():
            continue

        values = split_csv_line(line, delimiter)

        # Create row dict
        row = {}
        for i, header in enumerate(headers):
            if i < len(values):
                row[header.strip()] = values[i].strip()
            else:
                row[header.strip()] = ''

        order = extract_order_from_dict(row)
        if order.get('order_id'):
            orders.append(order)

    return orders


def split_csv_line(line, delimiter):
    """Split a CSV line handling quoted fields."""
    result = []
    current = ''
    in_quotes = False

    i = 0
    while i < len(line):
        char = line[i]

        if char == '"':
            if in_quotes and i + 1 < len(line) and line[i + 1] == '"':
                # Escaped quote
                current += '"'
                i += 1
            else:
                in_quotes = not in_quotes
        elif char == delimiter and not in_quotes:
            result.append(current)
            current = ''
        else:
            current += char

        i += 1

    # Add last field
    result.append(current)

    # Clean up quotes from values
    cleaned = []
    for value in result:
        value = value.strip()
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        cleaned.append(value)

    return cleaned


def parse_pdf(content):
    """
    Parse PDF file and extract order data.
    Uses basic text extraction - for production, consider using PyPDF2 or pdfplumber.
    """
    try:
        # Try to import PyPDF2 for PDF parsing
        try:
            import PyPDF2
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
            text = ''
            for page in pdf_reader.pages:
                text += page.extract_text() + '\n'
        except ImportError:
            # Fallback: try to extract text from PDF bytes directly
            text = extract_text_from_pdf_bytes(content)

        if not text.strip():
            raise ValueError('Could not extract text from PDF')

        # Try to parse the extracted text as orders
        orders = extract_orders_from_text(text)

        if not orders:
            raise ValueError('No orders found in PDF')

        return orders

    except Exception as e:
        raise ValueError(f'Failed to parse PDF: {str(e)}')


def extract_text_from_pdf_bytes(content):
    """Basic text extraction from PDF bytes."""
    text = ''
    try:
        # Decode as latin-1 to handle binary PDF content
        decoded = content.decode('latin-1')
        # Extract text between stream/endstream markers (simplified)
        import re
        streams = re.findall(r'stream\s*(.*?)\s*endstream', decoded, re.DOTALL)
        for stream in streams:
            # Try to decode if it's readable text
            readable = ''.join(c for c in stream if c.isprintable() or c.isspace())
            text += readable + '\n'
    except Exception:
        pass
    return text


def extract_orders_from_text(text):
    """Extract order data from plain text (from PDF)."""
    orders = []

    # Try to find order patterns in text
    # Pattern for Amazon-style order IDs
    order_id_pattern = r'\d{3}-\d{7}-\d{7}'
    order_ids = re.findall(order_id_pattern, text)

    # Pattern for amounts
    amount_pattern = r'\$?([\d,]+\.?\d*)'

    # Pattern for dates
    date_pattern = r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})'

    # Try to extract seller/store name from the document
    # Common patterns: "Seller: Name", "Store: Name", "From: Name", "Company: Name"
    seller_name = ''
    seller_patterns = [
        r'(?:Seller|Store|Shop|Merchant|Company|Business|Account)[\s:]+([A-Za-z0-9\s\-\_\.]+?)(?:\n|$|,)',
        r'(?:Sold by|Shipped by|From)[\s:]+([A-Za-z0-9\s\-\_\.]+?)(?:\n|$|,)',
    ]
    for pattern in seller_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            seller_name = match.group(1).strip()
            break

    for i, order_id in enumerate(order_ids):
        # Create a basic order with found ID
        order = {
            'order_id': order_id,
            'purchase_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'status': 'Pending',
            'total_amount': '0.00',
            'currency': 'USD',
            'items_count': 1,
            'fulfillment_channel': 'MFN',
            'customer_name': 'From PDF Import',
            'ship_address': 'N/A',
            'ship_city': 'N/A',
            'ship_state': 'N/A',
            'ship_postal': 'N/A',
            'ship_country': 'US',
            'buyer_email': 'N/A',
            'invoice_status': 'No Invoice',
            'seller_name': seller_name,
        }

        # Try to find associated data near the order ID
        idx = text.find(order_id)
        if idx >= 0:
            context = text[max(0, idx-200):min(len(text), idx+500)]

            # Try to find amount
            amounts = re.findall(amount_pattern, context)
            if amounts:
                order['total_amount'] = amounts[-1].replace(',', '')

            # Try to find date
            dates = re.findall(date_pattern, context)
            if dates:
                order['purchase_date'] = format_date(dates[0])

        orders.append(order)

    return orders


def normalize_invoice_status(status):
    """
    Normalize invoice status to consistent values.
    Returns 'Uploaded' or 'No Invoice' based on the input value.
    """
    if not status:
        return 'No Invoice'

    status_lower = str(status).lower().strip()

    # Values that indicate invoice is uploaded
    uploaded_values = [
        'uploaded', 'invoice', 'invoice uploaded', 'invoice_uploaded', 'invoiceuploaded',
        'yes', 'done', 'complete', 'completed',
        'submitted', 'sent', 'true', '1', 'approved', 'confirmed'
    ]

    # Values that indicate no invoice
    no_invoice_values = [
        'no invoice', 'no_invoice', 'noinvoice',
        'invoice not uploaded', 'invoice_not_uploaded', 'invoicenotuploaded',
        'pending', 'required', 'missing', 'not uploaded', 'not_uploaded', 'notuploaded',
        'no', 'none', 'needed', 'awaiting', 'false', '0', '', 'n/a'
    ]

    if status_lower in uploaded_values:
        return 'Uploaded'
    elif status_lower in no_invoice_values:
        return 'No Invoice'
    else:
        # If unrecognized, default to No Invoice
        return 'No Invoice'


def format_date(date_string):
    """Format various date formats to standard format."""
    if not date_string:
        return datetime.now().strftime('%Y-%m-%d %H:%M')

    date_string = str(date_string).strip()

    # Already in desired format
    if re.match(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}', date_string):
        return date_string

    # Try various date formats
    formats = [
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%SZ',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d',
        '%m/%d/%Y',
        '%d/%m/%Y',
        '%m-%d-%Y',
        '%d-%m-%Y',
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_string[:19], fmt)
            return dt.strftime('%Y-%m-%d %H:%M')
        except ValueError:
            continue

    # Return as-is if parsing fails
    return date_string
