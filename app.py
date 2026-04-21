from flask import Flask, render_template, jsonify, request, send_file
import io
from services.amazon_api import fetch_orders, upload_invoice_to_amazon
from services.data_parser import parse_uploaded_data
from services.invoice_generator import generate_invoice_pdf
from services.credential_manager import (
    save_credentials, load_credentials, has_credentials,
    test_api_connection, validate_credentials, delete_credentials,
    get_credentials_for_api
)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Initialize seller information from stored credentials
get_credentials_for_api()


@app.route('/')
def index():
    """Serve the main page with the orders grid."""
    return render_template('index.html')


@app.route('/api/credentials/status', methods=['GET'])
def credentials_status():
    """Check if credentials exist and if API is connected."""
    try:
        has_creds = has_credentials()

        if not has_creds:
            return jsonify({
                'has_credentials': False,
                'connected': False,
                'message': 'No credentials found'
            })

        # Test the connection
        connection_result = test_api_connection()
        
        # Load credentials to get marketplace and seller info
        creds = load_credentials()
        marketplace_id = creds.get('marketplace_id', 'A17E79C6D8DWNP') if creds else 'A17E79C6D8DWNP'
        seller_name = creds.get('seller_name', 'Your Company') if creds else 'Your Company'

        return jsonify({
            'has_credentials': True,
            'connected': connection_result['connected'],
            'message': connection_result['message'],
            'seller_name': seller_name,
            'marketplace_id': marketplace_id
        })
    except Exception as e:
        return jsonify({
            'has_credentials': False,
            'connected': False,
            'message': str(e)
        })


@app.route('/api/credentials/save', methods=['POST'])
def save_api_credentials():
    """Save API credentials securely."""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        # Validate required fields
        validation = validate_credentials(data)
        if not validation['valid']:
            return jsonify({
                'success': False,
                'error': f"Missing required fields: {', '.join(validation['missing'])}"
            }), 400

        # Test connection before saving
        connection_result = test_api_connection(data)

        if not connection_result['connected']:
            return jsonify({
                'success': False,
                'error': f"Connection test failed: {connection_result['message']}",
                'can_save_anyway': True
            }), 400

        # Save credentials
        if save_credentials(data):
            # Update environment variables with new credentials
            get_credentials_for_api()
            return jsonify({
                'success': True,
                'message': 'Credentials saved and connected successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to save credentials'
            }), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/credentials/save-force', methods=['POST'])
def save_credentials_force():
    """Save credentials without testing connection."""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        validation = validate_credentials(data)
        if not validation['valid']:
            return jsonify({
                'success': False,
                'error': f"Missing required fields: {', '.join(validation['missing'])}"
            }), 400

        if save_credentials(data):
            # Update environment variables with new credentials
            get_credentials_for_api()
            return jsonify({
                'success': True,
                'message': 'Credentials saved (connection not verified)'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to save credentials'
            }), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/credentials/test', methods=['POST'])
def test_credentials():
    """Test API credentials without saving."""
    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        result = test_api_connection(data)

        return jsonify({
            'success': result['connected'],
            'message': result['message']
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/credentials/delete', methods=['DELETE'])
def delete_api_credentials():
    """Delete stored credentials."""
    try:
        if delete_credentials():
            return jsonify({'success': True, 'message': 'Credentials deleted'})
        else:
            return jsonify({'success': False, 'error': 'Failed to delete credentials'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/credentials/load', methods=['GET'])
def load_api_credentials():
    """Load stored credentials (for populating the settings form)."""
    try:
        credentials = load_credentials()
        if credentials:
            return jsonify({
                'success': True,
                'credentials': credentials
            })
        else:
            return jsonify({
                'success': False,
                'credentials': None,
                'message': 'No credentials found'
            })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/orders')
def get_orders():
    """API endpoint to fetch orders from Amazon."""
    try:
        orders = fetch_orders(days_back=30)
        return jsonify({
            'success': True,
            'orders': orders,
            'count': len(orders)
        })
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 401
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Failed to fetch orders: {str(e)}'
        }), 500


@app.route('/api/upload', methods=['POST'])
def upload_data():
    """API endpoint to upload and parse order data from files."""
    try:
        # Check if file was uploaded
        if 'file' in request.files:
            file = request.files['file']
            if file.filename == '':
                return jsonify({'success': False, 'error': 'No file selected'}), 400

            # Read file content
            content = file.read()
            filename = file.filename.lower()

            # Determine format from extension
            if filename.endswith('.xml'):
                data_format = 'xml'
            elif filename.endswith('.json'):
                data_format = 'json'
            elif filename.endswith('.csv'):
                data_format = 'csv'
            elif filename.endswith('.pdf'):
                data_format = 'pdf'
            else:
                return jsonify({'success': False, 'error': 'Unsupported file format'}), 400

            orders = parse_uploaded_data(content, data_format)

        # Check if raw data was pasted
        elif request.is_json:
            data = request.get_json()
            content = data.get('content', '')
            data_format = data.get('format', 'auto')

            if not content:
                return jsonify({'success': False, 'error': 'No data provided'}), 400

            orders = parse_uploaded_data(content.encode('utf-8'), data_format)
        else:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        return jsonify({
            'success': True,
            'orders': orders,
            'count': len(orders)
        })

    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'Failed to parse data: {str(e)}'}), 500


@app.route('/api/invoice/<order_id>', methods=['POST'])
def generate_invoice(order_id):
    """Generate a PDF invoice for an order."""
    try:
        order_data = request.get_json()
        if not order_data:
            return jsonify({'success': False, 'error': 'Order data required'}), 400

        pdf_bytes = generate_invoice_pdf(order_data)

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'invoice-{order_id}.pdf'
        )
    except Exception as e:
        return jsonify({'success': False, 'error': f'Failed to generate invoice: {str(e)}'}), 500


@app.route('/api/invoice/upload', methods=['POST'])
def upload_invoices():
    """Upload invoices to Amazon Saudi seller account."""
    try:
        data = request.get_json()
        orders = data.get('orders', [])

        if not orders:
            return jsonify({'success': False, 'error': 'No orders provided'}), 400

        results = []
        for order in orders:
            order_id = order.get('order_id')
            try:
                # Generate PDF invoice with the specific order data
                pdf_bytes = generate_invoice_pdf(order)

                # Upload to Amazon with full order data for proper metadata
                result = upload_invoice_to_amazon(order_id, pdf_bytes, order_data=order)
                results.append({
                    'order_id': order_id,
                    'success': result.get('success', False),
                    'message': result.get('message', 'Uploaded')
                })
            except Exception as e:
                results.append({
                    'order_id': order_id,
                    'success': False,
                    'message': str(e)
                })

        successful = sum(1 for r in results if r['success'])
        return jsonify({
            'success': True,
            'results': results,
            'summary': f'{successful}/{len(results)} invoices uploaded successfully'
        })

    except Exception as e:
        return jsonify({'success': False, 'error': f'Failed to upload invoices: {str(e)}'}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
