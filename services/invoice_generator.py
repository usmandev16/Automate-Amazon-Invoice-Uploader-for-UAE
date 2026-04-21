"""
PDF Invoice Generator for Amazon Saudi Arabia orders.
Generates professional invoices that can be uploaded to Amazon Seller Central.
Beautiful, clean design matching Amazon invoice format.
"""
import io
import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, HRFlowable
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER


def generate_invoice_pdf(order, seller_info=None):
    """
    Generate a beautiful PDF invoice for an order.

    Args:
        order: Dictionary containing order details
        seller_info: Optional dictionary with seller details (name, logo_path, brand)

    Returns:
        bytes: PDF file content
    """
    buffer = io.BytesIO()

    # Default seller info (can be overridden from Amazon account or .env)
    if seller_info is None:
        seller_info = {
            'name': os.getenv('SELLER_NAME', 'Your Company Name'),
            'brand': os.getenv('SELLER_BRAND', ''),
            'logo_path': os.getenv('SELLER_LOGO_PATH', ''),
            'vat_number': os.getenv('SELLER_VAT_NUMBER', ''),
            'address': os.getenv('SELLER_ADDRESS', 'Saudi Arabia'),
        }

    # Override seller name with order data if available (from uploaded file)
    order_seller_name = order.get('seller_name', '')
    if order_seller_name and order_seller_name.strip():
        seller_info['name'] = order_seller_name.strip()

    # Create PDF document with clean margins
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )

    # Color palette
    primary_color = colors.HexColor('#232f3e')  # Dark blue (Amazon style)
    secondary_color = colors.HexColor('#ff9900')  # Orange accent
    text_dark = colors.HexColor('#1a1a1a')
    text_gray = colors.HexColor('#666666')
    text_light = colors.HexColor('#999999')
    border_color = colors.HexColor('#e0e0e0')
    bg_light = colors.HexColor('#f8f9fa')
    success_color = colors.HexColor('#28a745')

    # Styles
    styles = getSampleStyleSheet()

    # Large invoice title
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=32,
        fontName='Helvetica-Bold',
        textColor=primary_color,
        alignment=TA_RIGHT,
        spaceAfter=6,
        spaceBefore=0,
        leading=36,
    )

    # Invoice number style
    invoice_num_style = ParagraphStyle(
        'InvoiceNum',
        parent=styles['Normal'],
        fontSize=11,
        textColor=text_gray,
        alignment=TA_RIGHT,
        spaceBefore=8,
        leading=14,
    )

    # Section header style
    section_header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontSize=9,
        fontName='Helvetica-Bold',
        textColor=text_gray,
        spaceBefore=0,
        spaceAfter=3,
    )

    # Normal text
    normal_style = ParagraphStyle(
        'NormalText',
        parent=styles['Normal'],
        fontSize=10,
        textColor=text_dark,
        leading=14,
    )

    # Bold name style
    name_style = ParagraphStyle(
        'NameStyle',
        parent=styles['Normal'],
        fontSize=11,
        fontName='Helvetica-Bold',
        textColor=text_dark,
        leading=14,
    )

    # Seller company name
    company_style = ParagraphStyle(
        'CompanyName',
        parent=styles['Normal'],
        fontSize=14,
        fontName='Helvetica-Bold',
        textColor=text_dark,
    )

    # Build content
    content = []

    # === EXTRACT ORDER DATA ===
    order_id = order.get('order_id', 'N/A')

    # Parse purchase date for invoice
    purchase_date_str = order.get('purchase_date', '')
    try:
        if purchase_date_str:
            invoice_date = datetime.strptime(purchase_date_str[:10], '%Y-%m-%d')
        else:
            invoice_date = datetime.now()
    except:
        invoice_date = datetime.now()

    due_date = invoice_date  # Same day for paid invoices

    # Calculate item total (excluding shipping)
    total_amount = float(order.get('total_amount', 0))
    shipping_amount = float(order.get('shipping_amount', 0) or 0)
    item_total = total_amount - shipping_amount
    currency = order.get('currency', 'SAR')

    # Customer info
    customer_name = order.get('customer_name', 'N/A')
    ship_address = order.get('ship_address', '')
    ship_city = order.get('ship_city', '')
    ship_state = order.get('ship_state', '')

    # Build customer address
    customer_location = ship_city
    if ship_state and ship_state != 'N/A':
        customer_location += f", {ship_state}"

    # ==========================================
    # HEADER SECTION - Logo/Company | Invoice Title
    # ==========================================

    left_header = []

    # Add logo if available
    logo_path = seller_info.get('logo_path', '')
    if logo_path and os.path.exists(logo_path):
        try:
            logo = Image(logo_path, width=50*mm, height=20*mm)
            logo.hAlign = 'LEFT'
            left_header.append(logo)
            left_header.append(Spacer(1, 3*mm))
        except:
            pass

    # Company name
    left_header.append(Paragraph(seller_info.get('name', 'Your Company Name'), company_style))

    # Right side - Invoice title and number in a vertical table for proper spacing
    invoice_title_data = [
        [Paragraph("INVOICE", title_style)],
        [Paragraph(f"# {order_id}", invoice_num_style)],
    ]
    invoice_title_table = Table(invoice_title_data, colWidths=[75*mm])
    invoice_title_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (0, 0), 4),
        ('BOTTOMPADDING', (0, 1), (0, 1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))

    header_table = Table([[left_header, invoice_title_table]], colWidths=[95*mm, 75*mm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    content.append(header_table)
    content.append(Spacer(1, 8*mm))

    # ==========================================
    # BILL TO / SHIP TO | INVOICE DETAILS
    # ==========================================

    # Bill To content
    bill_to = []
    bill_to.append(Paragraph("Bill To:", section_header_style))
    bill_to.append(Paragraph(customer_name, name_style))
    bill_to.append(Paragraph(customer_location, normal_style))

    # Ship To content
    ship_to = []
    ship_to.append(Paragraph("Ship To:", section_header_style))
    ship_to.append(Paragraph(customer_name, name_style))
    ship_to.append(Paragraph(customer_location, normal_style))

    # Invoice details (right side)
    details_data = [
        ['Date:', invoice_date.strftime('%b %d, %Y')],
        ['Payment Terms:', 'Amazon'],
        ['Due Date:', due_date.strftime('%b %d, %Y')],
        ['PO Number:', order_id],
    ]

    details_table = Table(details_data, colWidths=[30*mm, 40*mm])
    details_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (0, -1), text_gray),
        ('TEXTCOLOR', (1, 0), (1, -1), text_dark),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))

    # Balance Due box - prominent with border
    balance_data = [['Balance Due:', f'{currency} 0.00']]
    balance_table = Table(balance_data, colWidths=[30*mm, 40*mm])
    balance_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('TEXTCOLOR', (0, 0), (-1, -1), success_color),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('BOX', (0, 0), (-1, -1), 1, border_color),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0fff4')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))

    right_details = []
    right_details.append(details_table)
    right_details.append(Spacer(1, 4*mm))
    right_details.append(balance_table)

    # Combine Bill To, Ship To, and Details
    address_row = [[bill_to, ship_to, right_details]]
    address_table = Table(address_row, colWidths=[55*mm, 55*mm, 60*mm])
    address_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    content.append(address_table)
    content.append(Spacer(1, 12*mm))

    # ==========================================
    # ITEMS TABLE
    # ==========================================

    items_count = int(order.get('items_count', 1))
    if items_count < 1:
        items_count = 1

    unit_rate = item_total / items_count
    item_name = order.get('product_name', order.get('item_name', 'Order Items'))

    # Table with header
    items_data = [
        ['Item', 'Quantity', 'Rate', 'Amount'],
        [item_name, str(items_count), f'{currency} {unit_rate:.2f}', f'{currency} {item_total:.2f}']
    ]

    items_table = Table(items_data, colWidths=[80*mm, 28*mm, 30*mm, 32*mm])
    items_table.setStyle(TableStyle([
        # Header styling - dark background
        ('BACKGROUND', (0, 0), (-1, 0), primary_color),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (-1, 0), 'CENTER'),

        # Data row styling
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TEXTCOLOR', (0, 1), (-1, -1), text_dark),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),
        ('ALIGN', (1, 1), (1, -1), 'CENTER'),
        ('ALIGN', (2, 1), (-1, -1), 'CENTER'),

        # Alternating row colors
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),

        # Borders
        ('LINEBELOW', (0, 0), (-1, 0), 0, colors.white),
        ('LINEBELOW', (0, -1), (-1, -1), 1, border_color),

        # Padding
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 1), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),

        # Rounded corners effect with box
        ('BOX', (0, 0), (-1, -1), 0.5, border_color),
    ]))
    content.append(items_table)
    content.append(Spacer(1, 8*mm))

    # ==========================================
    # TOTALS SECTION
    # ==========================================

    totals_data = [
        ['Total:', f'{currency} {item_total:.2f}'],
        ['Amount Paid:', f'{currency} {item_total:.2f}'],
    ]

    totals_table = Table(totals_data, colWidths=[32*mm, 32*mm])
    totals_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), text_gray),
        ('TEXTCOLOR', (1, 0), (1, -1), text_dark),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LINEABOVE', (0, 0), (-1, 0), 0.5, border_color),
    ]))

    # Right-align the totals
    totals_wrapper = Table([[None, totals_table]], colWidths=[106*mm, 64*mm])
    totals_wrapper.setStyle(TableStyle([
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    content.append(totals_wrapper)
    content.append(Spacer(1, 20*mm))

    # ==========================================
    # FOOTER
    # ==========================================

    # Decorative line
    content.append(HRFlowable(width="100%", thickness=0.5, color=border_color))
    content.append(Spacer(1, 5*mm))

    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=text_light,
        alignment=TA_CENTER,
    )

    content.append(Paragraph("Thank you for your business!", footer_style))
    if seller_info.get('vat_number'):
        content.append(Spacer(1, 2*mm))
        content.append(Paragraph(f"VAT Registration Number: {seller_info.get('vat_number')}", footer_style))

    # Build PDF
    doc.build(content)

    buffer.seek(0)
    return buffer.getvalue()


def generate_bulk_invoices(orders, seller_info=None):
    """
    Generate invoices for multiple orders.

    Args:
        orders: List of order dictionaries
        seller_info: Optional seller details

    Returns:
        List of tuples: (order_id, pdf_bytes)
    """
    invoices = []
    for order in orders:
        try:
            pdf_bytes = generate_invoice_pdf(order, seller_info)
            invoices.append((order.get('order_id'), pdf_bytes))
        except Exception as e:
            print(f"Error generating invoice for {order.get('order_id')}: {e}")
    return invoices
