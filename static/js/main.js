document.addEventListener('DOMContentLoaded', function() {
    var fetchBtn = document.getElementById('fetchBtn');
    var btnText = fetchBtn.querySelector('.btn-text');
    var spinner = fetchBtn.querySelector('.spinner');
    var ordersBody = document.getElementById('ordersBody');
    var errorMessage = document.getElementById('errorMessage');
    var orderStats = document.getElementById('orderStats');
    var orderCount = document.getElementById('orderCount');

    var ordersData = [];
    var selectAllCheckbox = document.getElementById('selectAll');
    var uploadToAmazonBtn = document.getElementById('uploadToAmazonBtn');
    var selectedCountEl = document.getElementById('selectedCount');

    // Upload modal elements
    var uploadBtn = document.getElementById('uploadBtn');
    var uploadModal = document.getElementById('uploadModal');
    var closeModalBtn = document.getElementById('closeModal');
    var cancelUploadBtn = document.getElementById('cancelUpload');
    var processUploadBtn = document.getElementById('processUpload');
    var fileInput = document.getElementById('fileInput');
    var dropzone = document.getElementById('dropzone');
    var selectedFileDiv = document.getElementById('selectedFile');
    var fileNameSpan = document.getElementById('fileName');
    var removeFileBtn = document.getElementById('removeFile');
    var pasteDataArea = document.getElementById('pasteData');
    var dataFormatSelect = document.getElementById('dataFormat');
    var tabBtns = document.querySelectorAll('.tab-btn');

    var selectedFile = null;



    // Order tabs elements
    var orderTabBtns = document.querySelectorAll('.order-tab-btn');
    var currentOrdersCountEl = document.getElementById('currentOrdersCount');
    var pastOrdersCountEl = document.getElementById('pastOrdersCount');
    var currentTab = 'current'; // Default to current orders

    // No Invoice button elements
    var noInvoiceBtn = document.getElementById('noInvoiceBtn');
    var noInvoiceCountEl = document.getElementById('noInvoiceCount');

    // Credential modal elements
    var credentialModal = document.getElementById('credentialModal');
    var credentialError = document.getElementById('credentialError');
    var credentialSuccess = document.getElementById('credentialSuccess');
    var credentialSubtitle = document.getElementById('credentialSubtitle');
    var skipCredentialsBtn = document.getElementById('skipCredentials');
    var testConnectionBtn = document.getElementById('testConnection');
    var saveCredentialsBtn = document.getElementById('saveCredentials');
    var connectionStatus = document.getElementById('connectionStatus');

    // Store info elements
    var storeInfo = document.getElementById('storeInfo');
    var storeName = document.getElementById('storeName');
    var storeRegion = document.getElementById('storeRegion');

    // Connection state
    var isConnected = false;

    // Marketplace ID to region name mapping
    var marketplaceMap = {
        'A17E79C6D8DWNP': 'Saudi Arabia',
        'A2VIGQ35RCS4UG': 'UAE',
        'ATVPDKIKX0DER': 'United States',
        'A1F83G8C2ARO7P': 'United Kingdom'
    };

    function getMarketplaceName(marketplaceId) {
        return marketplaceMap[marketplaceId] || marketplaceId;
    }

    // Check credentials on startup
    checkCredentialsStatus();

    fetchBtn.addEventListener('click', fetchOrders);
    selectAllCheckbox.addEventListener('change', handleSelectAll);
    uploadToAmazonBtn.addEventListener('click', handleBulkUpload);
    
    if (noInvoiceBtn) {
        noInvoiceBtn.addEventListener('click', handleNoInvoiceClick);
    }


    // Order tab event listeners
    for (var t = 0; t < orderTabBtns.length; t++) {
        orderTabBtns[t].addEventListener('click', handleOrderTabClick);
    }

    // Upload modal event listeners
    uploadBtn.addEventListener('click', openUploadModal);
    closeModalBtn.addEventListener('click', closeUploadModal);
    cancelUploadBtn.addEventListener('click', closeUploadModal);
    processUploadBtn.addEventListener('click', processUpload);
    fileInput.addEventListener('change', handleFileSelect);
    removeFileBtn.addEventListener('click', removeSelectedFile);

    // Credential modal event listeners
    if (skipCredentialsBtn) {
        skipCredentialsBtn.addEventListener('click', closeCredentialModal);
    }
    if (testConnectionBtn) {
        testConnectionBtn.addEventListener('click', testCredentials);
    }
    if (saveCredentialsBtn) {
        saveCredentialsBtn.addEventListener('click', saveCredentials);
    }
    
    // Credential modal close button
    var credentialCloseBtn = document.getElementById('credentialClose');
    if (credentialCloseBtn) {
        credentialCloseBtn.addEventListener('click', closeCredentialModal);
    }
    
    if (credentialModal) {
        credentialModal.querySelector('.modal-backdrop').addEventListener('click', function(e) {
            // Only close if clicking the backdrop, not the modal content
            if (e.target.classList.contains('modal-backdrop')) {
                closeCredentialModal();
            }
        });
    }

    // Instructions modal
    var instructionsBtn = document.getElementById('instructionsBtn');
    var instructionsModal = document.getElementById('instructionsModal');
    var closeInstructionsBtn = document.getElementById('closeInstructions');
    var closeInstructionsBtnFooter = document.getElementById('closeInstructionsBtn');
    
    if (instructionsBtn) {
        instructionsBtn.addEventListener('click', function() {
            instructionsModal.classList.remove('hidden');
        });
    }
    
    if (closeInstructionsBtn) {
        closeInstructionsBtn.addEventListener('click', function() {
            instructionsModal.classList.add('hidden');
        });
    }
    
    if (closeInstructionsBtnFooter) {
        closeInstructionsBtnFooter.addEventListener('click', function() {
            instructionsModal.classList.add('hidden');
        });
    }
    
    if (instructionsModal) {
        instructionsModal.querySelector('.modal-backdrop').addEventListener('click', function(e) {
            if (e.target.classList.contains('modal-backdrop')) {
                instructionsModal.classList.add('hidden');
            }
        });
    }

    // API Settings button (bottom right)
    var apiSettingsBtn = document.getElementById('apiSettingsBtn');
    if (apiSettingsBtn) {
        apiSettingsBtn.addEventListener('click', openApiSettings);
    }

    // Tab switching
    for (var t = 0; t < tabBtns.length; t++) {
        tabBtns[t].addEventListener('click', handleTabClick);
    }

    // Drag and drop
    dropzone.addEventListener('dragover', handleDragOver);
    dropzone.addEventListener('dragleave', handleDragLeave);
    dropzone.addEventListener('drop', handleDrop);
    dropzone.addEventListener('click', function() { fileInput.click(); });

    // Close modal on backdrop click
    uploadModal.querySelector('.modal-backdrop').addEventListener('click', closeUploadModal);

    // ==========================================
    // MOBILE TOUCH ENHANCEMENTS
    // ==========================================

    // Prevent double-tap zoom on buttons and links
    if (document.addEventListener) {
        document.addEventListener('touchstart', function(e) {
            if (e.target.tagName.toLowerCase() === 'button' || 
                e.target.tagName.toLowerCase() === 'a' ||
                e.target.closest('button') ||
                e.target.closest('a')) {
                e.preventDefault();
                e.target.click();
            }
        }, { passive: false });
    }

    // Enable touch feedback on mobile buttons
    document.querySelectorAll('button, a').forEach(function(element) {
        element.addEventListener('touchstart', function() {
            this.style.opacity = '0.7';
        });
        element.addEventListener('touchend', function() {
            this.style.opacity = '1';
        });
    });

    // Improve table scrolling on mobile
    var tableContainer = document.querySelector('.table-container');
    if (tableContainer) {
        tableContainer.addEventListener('touchstart', function(e) {
            this.scrollLeft = this.scrollLeft;
        }, { passive: true });
    }

    // Add mobile-specific touch feedback to checkboxes
    var allCheckboxes = document.querySelectorAll('input[type="checkbox"]');
    allCheckboxes.forEach(function(checkbox) {
        checkbox.addEventListener('touchstart', function(e) {
            e.target.style.transform = 'scale(1.1)';
        });
        checkbox.addEventListener('touchend', function(e) {
            e.target.style.transform = 'scale(1)';
        });
    });

    // Handle modal on mobile (prevent body scroll)
    function preventBodyScroll() {
        document.body.style.overflow = 'hidden';
        document.body.style.position = 'fixed';
        document.body.style.width = '100%';
    }

    function enableBodyScroll() {
        document.body.style.overflow = '';
        document.body.style.position = '';
        document.body.style.width = '';
    }

    // Override modal close functions to use new scroll handlers
    var originalCloseUploadModal = closeUploadModal;
    closeUploadModal = function() {
        uploadModal.classList.add('hidden');
        enableBodyScroll();
    };

    // Override open modal function
    var originalOpenUploadModal = openUploadModal;
    openUploadModal = function() {
        uploadModal.classList.remove('hidden');
        preventBodyScroll();
    };

    // Handle soft keyboard on iOS (prevent shift when keyboard appears)
    if (/iPhone|iPad|iPod/.test(navigator.userAgent)) {
        document.addEventListener('touchmove', function(e) {
            if (e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
                e.preventDefault();
            }
        }, { passive: false });
    }

    // ==========================================
    // CREDENTIAL MANAGEMENT FUNCTIONS
    // ============================================

    function checkCredentialsStatus() {
        fetch('/api/credentials/status')
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.has_credentials && data.connected) {
                    // Connected successfully
                    isConnected = true;
                    showConnectionStatus(true, 'Connected to Amazon API');
                    
                    // Display store name and region
                    if (data.seller_name && data.marketplace_id) {
                        storeName.textContent = data.seller_name;
                        storeRegion.textContent = getMarketplaceName(data.marketplace_id);
                        storeInfo.classList.remove('hidden');
                    }
                } else if (data.has_credentials && !data.connected) {
                    // Has credentials but not connected - show popup to fix
                    isConnected = false;
                    showConnectionStatus(false, 'API not connected');
                    storeInfo.classList.add('hidden');
                    showCredentialModal('Connection failed. Please check your API credentials.');
                } else {
                    // No credentials - show popup to configure
                    isConnected = false;
                    storeInfo.classList.add('hidden');
                    showCredentialModal('Please configure your Amazon API credentials to get started.');
                }
            })
            .catch(function(err) {
                // Network error or server not running - show popup
                isConnected = false;
                storeInfo.classList.add('hidden');
                console.log('Could not check credentials status:', err);
                showCredentialModal('Unable to check API status. Please configure your credentials.');
            });
    }

    function showCredentialModal(message) {
        if (credentialModal) {
            credentialModal.classList.remove('hidden');
            document.body.style.overflow = 'hidden';
            if (message && credentialSubtitle) {
                credentialSubtitle.textContent = message;
            }
        }
    }

    function closeCredentialModal() {
        if (credentialModal) {
            credentialModal.classList.add('hidden');
            document.body.style.overflow = '';
            hideCredentialError();
            hideCredentialSuccess();
        }
    }

    function getCredentialFormData() {
        return {
            lwa_app_id: document.getElementById('lwaAppId').value.trim(),
            lwa_client_secret: document.getElementById('lwaClientSecret').value.trim(),
            refresh_token: document.getElementById('refreshToken').value.trim(),
            aws_access_key: document.getElementById('awsAccessKey').value.trim(),
            aws_secret_key: document.getElementById('awsSecretKey').value.trim(),
            role_arn: document.getElementById('roleArn').value.trim(),
            marketplace_id: document.getElementById('marketplaceId').value,
            seller_name: document.getElementById('sellerName').value.trim(),
            seller_vat: document.getElementById('sellerVat').value.trim(),
            seller_brand: document.getElementById('sellerBrand').value.trim(),
            seller_address: document.getElementById('sellerAddress').value.trim()
        };
    }

    function testCredentials() {
        var data = getCredentialFormData();
        hideCredentialError();
        hideCredentialSuccess();

        // Show loading state
        testConnectionBtn.disabled = true;
        testConnectionBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin"><circle cx="12" cy="12" r="10"/></svg> Testing...';

        fetch('/api/credentials/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        })
        .then(function(response) { return response.json(); })
        .then(function(result) {
            if (result.success) {
                showCredentialSuccess('Connection successful! ' + result.message);
            } else {
                showCredentialError('Connection failed: ' + result.message);
            }
        })
        .catch(function(err) {
            showCredentialError('Network error: Could not test connection');
        })
        .finally(function() {
            testConnectionBtn.disabled = false;
            testConnectionBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 11-5.93-9.14"/><polyline points="22,4 12,14.01 9,11.01"/></svg> Test Connection';
        });
    }

    function saveCredentials() {
        var data = getCredentialFormData();
        hideCredentialError();
        hideCredentialSuccess();

        // Basic validation
        if (!data.lwa_app_id || !data.lwa_client_secret || !data.refresh_token ||
            !data.aws_access_key || !data.aws_secret_key || !data.role_arn || !data.seller_name) {
            showCredentialError('Please fill in all required fields');
            return;
        }

        // Show loading state
        saveCredentialsBtn.disabled = true;
        saveCredentialsBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin"><circle cx="12" cy="12" r="10"/></svg> Saving...';

        fetch('/api/credentials/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        })
        .then(function(response) { return response.json(); })
        .then(function(result) {
            if (result.success) {
                showCredentialSuccess(result.message);
                isConnected = true;
                showConnectionStatus(true, 'Connected to Amazon API');
                setTimeout(function() {
                    closeCredentialModal();
                }, 1500);
            } else {
                showCredentialError(result.error || 'Failed to save credentials');
                // If connection test failed but user can save anyway
                if (result.can_save_anyway) {
                    showCredentialError(result.error + ' - You can save anyway without connection verification.');
                }
            }
        })
        .catch(function(err) {
            showCredentialError('Network error: Could not save credentials');
        })
        .finally(function() {
            saveCredentialsBtn.disabled = false;
            saveCredentialsBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 21H5a2 2 0 01-2-2V5a2 2 0 012-2h11l5 5v11a2 2 0 01-2 2z"/><polyline points="17,21 17,13 7,13 7,21"/><polyline points="7,3 7,8 15,8"/></svg> Save & Connect';
        });
    }

    function showCredentialError(message) {
        if (credentialError) {
            credentialError.textContent = message;
            credentialError.classList.remove('hidden');
        }
    }

    function hideCredentialError() {
        if (credentialError) {
            credentialError.classList.add('hidden');
        }
    }

    function showCredentialSuccess(message) {
        if (credentialSuccess) {
            credentialSuccess.textContent = message;
            credentialSuccess.classList.remove('hidden');
        }
    }

    function hideCredentialSuccess() {
        if (credentialSuccess) {
            credentialSuccess.classList.add('hidden');
        }
    }

    function showConnectionStatus(connected, message) {
        if (connectionStatus) {
            connectionStatus.classList.remove('hidden');
            var indicator = connectionStatus.querySelector('.connection-indicator');
            var text = connectionStatus.querySelector('.connection-text');

            if (connected) {
                indicator.classList.add('connected');
                indicator.classList.remove('disconnected');
            } else {
                indicator.classList.remove('connected');
                indicator.classList.add('disconnected');
            }
            text.textContent = message;

            // Auto-hide after 5 seconds
            setTimeout(function() {
                connectionStatus.classList.add('hidden');
            }, 5000);
        }

        // Update API settings button appearance
        updateApiSettingsButtonState(connected);
    }

    function updateApiSettingsButtonState(connected) {
        var apiSettingsBtn = document.getElementById('apiSettingsBtn');
        if (apiSettingsBtn) {
            apiSettingsBtn.classList.remove('connected', 'disconnected');
            if (connected) {
                apiSettingsBtn.classList.add('connected');
            } else {
                apiSettingsBtn.classList.add('disconnected');
            }
        }
    }

    function openApiSettings() {
        // Load existing credentials and show the modal
        loadExistingCredentials();
        showCredentialModal('Manage your Amazon API credentials');
    }

    function loadExistingCredentials() {
        fetch('/api/credentials/load')
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success && data.credentials) {
                    var creds = data.credentials;
                    // Populate form fields with existing data
                    if (document.getElementById('lwaAppId')) {
                        document.getElementById('lwaAppId').value = creds.lwa_app_id || '';
                    }
                    if (document.getElementById('lwaClientSecret')) {
                        document.getElementById('lwaClientSecret').value = creds.lwa_client_secret || '';
                    }
                    if (document.getElementById('refreshToken')) {
                        document.getElementById('refreshToken').value = creds.refresh_token || '';
                    }
                    if (document.getElementById('awsAccessKey')) {
                        document.getElementById('awsAccessKey').value = creds.aws_access_key || '';
                    }
                    if (document.getElementById('awsSecretKey')) {
                        document.getElementById('awsSecretKey').value = creds.aws_secret_key || '';
                    }
                    if (document.getElementById('roleArn')) {
                        document.getElementById('roleArn').value = creds.role_arn || '';
                    }
                    if (document.getElementById('marketplaceId')) {
                        document.getElementById('marketplaceId').value = creds.marketplace_id || 'A17E79C6D8DWNP';
                    }
                    if (document.getElementById('sellerName')) {
                        document.getElementById('sellerName').value = creds.seller_name || '';
                    }
                    if (document.getElementById('sellerVat')) {
                        document.getElementById('sellerVat').value = creds.seller_vat || '';
                    }
                    if (document.getElementById('sellerBrand')) {
                        document.getElementById('sellerBrand').value = creds.seller_brand || '';
                    }
                    if (document.getElementById('sellerAddress')) {
                        document.getElementById('sellerAddress').value = creds.seller_address || '';
                    }
                }
            })
            .catch(function(err) {
                console.log('Could not load existing credentials:', err);
            });
    }

    function fetchOrders() {
        // Check if API is connected before attempting to fetch from Amazon
        if (!isConnected) {
            showCredentialModal('API credentials required to fetch orders from Amazon. Please configure your credentials or use the Upload button to load orders from a file.');
            return;
        }

        setLoading(true);
        hideError();
        hideStats();

        fetch('/api/orders')
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.success) {
                    ordersData = data.orders;
                    updateOrderTabCounts();
                    
                    // Display current orders tab by default
                    currentTab = 'current';
                    var currentOrders = ordersData.filter(function(order) {
                        return isCurrentOrder(order);
                    });
                    
                    renderOrders(currentOrders);
                    showStats(currentOrders.length);
                    
                    // Update tab button states
                    for (var i = 0; i < orderTabBtns.length; i++) {
                        if (orderTabBtns[i].getAttribute('data-tab') === 'current') {
                            orderTabBtns[i].classList.add('active');
                        } else {
                            orderTabBtns[i].classList.remove('active');
                        }
                    }
                    
                    // Auto-select all current orders
                    setTimeout(function() {
                        var checkboxes = document.querySelectorAll('.order-checkbox');
                        for (var j = 0; j < checkboxes.length; j++) {
                            checkboxes[j].checked = true;
                        }
                        selectAllCheckbox.checked = checkboxes.length > 0;
                        updateSelectedCount();
                    }, 50);
                } else {
                    showError(data.error || 'Failed to fetch orders');
                }
            })
            .catch(function() {
                showError('Network error: Could not connect to server');
            })
            .finally(function() {
                setLoading(false);
            });
    }

    function renderOrders(orders) {
        if (orders.length === 0) {
            ordersBody.innerHTML = '<tr class="empty-row"><td colspan="9">No orders found</td></tr>';
            selectAllCheckbox.checked = false;
            return;
        }

        var html = '';
        for (var i = 0; i < orders.length; i++) {
            var order = orders[i];
            // Find the original index in ordersData for proper operations
            var originalIndex = ordersData.indexOf(order);
            if (originalIndex === -1) originalIndex = i;

            // Determine invoice status
            var invoiceUploaded = !isNoInvoiceOrder(order);
            var invoiceStatusClass = invoiceUploaded ? 'invoice-uploaded' : 'invoice-pending';
            var invoiceStatusText = invoiceUploaded ? 'Uploaded' : 'No Invoice';

            html += '<tr>';
            html += '<td class="checkbox-col"><input type="checkbox" class="order-checkbox" data-index="' + originalIndex + '" data-order-id="' + escapeHtml(order.order_id) + '"></td>';
            html += '<td title="' + escapeHtml(order.order_id) + '"><span class="order-id">' + escapeHtml(order.order_id) + '</span></td>';
            html += '<td class="date-col">' + escapeHtml(order.purchase_date) + '</td>';
            html += '<td class="customer-name" title="' + escapeHtml(order.customer_name) + '">' + truncateText(order.customer_name, 25) + '</td>';
            html += '<td><span class="' + getStatusClass(order.status) + '">' + escapeHtml(order.status) + '</span></td>';
            html += '<td class="amount">' + escapeHtml(order.currency) + ' ' + escapeHtml(order.total_amount) + '</td>';
            html += '<td class="items-col">' + order.items_count + '</td>';
            // Invoice status column
            html += '<td class="invoice-col"><span class="invoice-badge ' + invoiceStatusClass + '">' + invoiceStatusText + '</span></td>';
            html += '<td class="actions-col">';
            html += '<button class="btn-download" data-index="' + originalIndex + '" title="Download Invoice"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3"/></svg></button>';
            // Individual upload button - only show if invoice not uploaded
            if (!invoiceUploaded) {
                html += '<button class="btn-upload-single" data-index="' + originalIndex + '" data-order-id="' + escapeHtml(order.order_id) + '" title="Upload Invoice to Amazon"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12"/></svg></button>';
            }
            html += '<button class="btn-delete" data-index="' + originalIndex + '" title="Delete Order"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2M10 11v6M14 11v6"/></svg></button>';
            html += '</td>';
            html += '</tr>';
        }
        ordersBody.innerHTML = html;

        selectAllCheckbox.checked = false;

        var downloadBtns = document.querySelectorAll('.btn-download');
        for (var j = 0; j < downloadBtns.length; j++) {
            downloadBtns[j].addEventListener('click', handleDownload);
        }

        var deleteBtns = document.querySelectorAll('.btn-delete');
        for (var d = 0; d < deleteBtns.length; d++) {
            deleteBtns[d].addEventListener('click', handleDeleteOrder);
        }

        // Individual upload buttons
        var uploadSingleBtns = document.querySelectorAll('.btn-upload-single');
        for (var u = 0; u < uploadSingleBtns.length; u++) {
            uploadSingleBtns[u].addEventListener('click', handleSingleUpload);
        }

        var checkboxes = document.querySelectorAll('.order-checkbox');
        for (var k = 0; k < checkboxes.length; k++) {
            checkboxes[k].addEventListener('change', updateSelectAllState);
        }
    }

    function handleSelectAll() {
        var checkboxes = document.querySelectorAll('.order-checkbox');
        for (var i = 0; i < checkboxes.length; i++) {
            checkboxes[i].checked = selectAllCheckbox.checked;
        }
        updateSelectedCount();
    }

    function updateSelectAllState() {
        var checkboxes = document.querySelectorAll('.order-checkbox');
        var allChecked = true;
        for (var i = 0; i < checkboxes.length; i++) {
            if (!checkboxes[i].checked) {
                allChecked = false;
                break;
            }
        }
        selectAllCheckbox.checked = checkboxes.length > 0 && allChecked;
        updateSelectedCount();
    }

    function updateSelectedCount() {
        var count = document.querySelectorAll('.order-checkbox:checked').length;
        selectedCountEl.textContent = count + ' selected';
    }

    function getSelectedOrders() {
        var selected = [];
        var checkboxes = document.querySelectorAll('.order-checkbox:checked');
        for (var i = 0; i < checkboxes.length; i++) {
            var index = parseInt(checkboxes[i].getAttribute('data-index'));
            if (ordersData[index]) {
                selected.push(ordersData[index]);
            }
        }
        return selected;
    }

    function handleBulkUpload() {
        var selectedOrders = getSelectedOrders();
        if (selectedOrders.length === 0) {
            showError('Please select at least one order to upload.');
            return;
        }

        // Check if API is connected before attempting upload
        if (!isConnected) {
            showCredentialModal('API credentials required to upload invoices to Amazon. Please configure your credentials.');
            return;
        }

        var originalHTML = uploadToAmazonBtn.innerHTML;
        uploadToAmazonBtn.disabled = true;
        uploadToAmazonBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg> Uploading...';

        // Upload invoices to Amazon
        fetch('/api/invoice/upload', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ orders: selectedOrders })
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                var message = data.summary + '\n\n';
                data.results.forEach(function(r) {
                    message += r.order_id + ': ' + (r.success ? 'Success' : 'Failed - ' + r.message) + '\n';
                    // Mark order as having invoice uploaded if successful
                    if (r.success) {
                        markOrderInvoiceUploaded(r.order_id);
                    }
                });
                alert(message);
                
                // Clear all selections
                selectAllCheckbox.checked = false;
                selectAllCheckbox.dispatchEvent(new Event('change'));
                
                // Update counts and refresh view
                updateOrderTabCounts();
                
                // Refresh the view to update invoice status badges based on current tab
                if (currentTab === 'current') {
                    var currentOrders = ordersData.filter(function(order) {
                        return isCurrentOrder(order);
                    });
                    renderOrders(currentOrders);
                    showStats(currentOrders.length);
                } else if (currentTab === 'past') {
                    var pastOrders = ordersData.filter(function(order) {
                        return isPastOrder(order);
                    });
                    renderOrders(pastOrders);
                    showStats(pastOrders.length);
                }
                
                // Ensure no-invoice count is updated
                updateOrderTabCounts();
            } else {
                showError(data.error || 'Failed to upload invoices');
            }
        })
        .catch(function(err) {
            showError('Network error: Could not upload invoices');
        })
        .finally(function() {
            uploadToAmazonBtn.disabled = false;
            uploadToAmazonBtn.innerHTML = originalHTML;
        });
    }

    function handleSingleUpload(e) {
        var btn = e.target.closest('.btn-upload-single');
        var index = parseInt(btn.getAttribute('data-index'));
        var order = ordersData[index];

        if (!order) return;

        // Check if API is connected before attempting upload
        if (!isConnected) {
            showCredentialModal('API credentials required to upload invoices to Amazon. Please configure your credentials.');
            return;
        }

        // Show loading state on button
        var originalHTML = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin"><circle cx="12" cy="12" r="10"/></svg>';

        // Upload single invoice to Amazon
        fetch('/api/invoice/upload', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ orders: [order] })
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success && data.results && data.results.length > 0) {
                var result = data.results[0];
                if (result.success) {
                    markOrderInvoiceUploaded(order.order_id);
                    
                    updateOrderTabCounts();
                    
                    // Refresh the view to update invoice status badge
                    if (currentTab === 'current') {
                        var currentOrders = ordersData.filter(function(o) {
                            return isCurrentOrder(o);
                        });
                        renderOrders(currentOrders);
                        showStats(currentOrders.length);
                    } else if (currentTab === 'past') {
                        var pastOrders = ordersData.filter(function(o) {
                            return isPastOrder(o);
                        });
                        renderOrders(pastOrders);
                        showStats(pastOrders.length);
                    }
                    alert('Invoice uploaded successfully for order ' + order.order_id);
                } else {
                    showError('Failed to upload invoice: ' + result.message);
                    btn.disabled = false;
                    btn.innerHTML = originalHTML;
                }
            } else {
                showError(data.error || 'Failed to upload invoice');
                btn.disabled = false;
                btn.innerHTML = originalHTML;
            }
        })
        .catch(function(err) {
            showError('Network error: Could not upload invoice');
            btn.disabled = false;
            btn.innerHTML = originalHTML;
        });
    }

    function handleDeleteOrder(e) {
        var btn = e.target.closest('.btn-delete');
        var index = parseInt(btn.getAttribute('data-index'));
        var order = ordersData[index];

        if (!order) return;

        if (confirm('Are you sure you want to delete order ' + order.order_id + '?')) {
            deleteOrderByIndex(index);
        }
    }

    function deleteOrderByIndex(index) {
        ordersData.splice(index, 1);
        
        updateOrderTabCounts();
        
        // Refresh view based on current tab
        if (currentTab === 'current') {
            var currentOrders = ordersData.filter(function(order) {
                return isCurrentOrder(order);
            });
            renderOrders(currentOrders);
            showStats(currentOrders.length);
        } else if (currentTab === 'past') {
            var pastOrders = ordersData.filter(function(order) {
                return isPastOrder(order);
            });
            renderOrders(pastOrders);
            showStats(pastOrders.length);
        }
        updateSelectedCount();
    }

    function handleNoInvoiceClick() {
        // Select all orders with no invoice in the current view
        var checkboxes = document.querySelectorAll('.order-checkbox');
        var count = 0;
        
        for (var i = 0; i < checkboxes.length; i++) {
            var index = parseInt(checkboxes[i].getAttribute('data-index'));
            var order = ordersData[index];
            
            if (order && isNoInvoiceOrder(order)) {
                checkboxes[i].checked = true;
                count++;
            } else {
                checkboxes[i].checked = false;
            }
        }
        
        updateSelectAllState();
        updateSelectedCount();
    }

    function handleOrderTabClick(e) {
        var btn = e.target.closest('.order-tab-btn');
        if (!btn) return;

        var tabName = btn.getAttribute('data-tab');
        currentTab = tabName;

        // Update active button
        for (var i = 0; i < orderTabBtns.length; i++) {
            orderTabBtns[i].classList.remove('active');
        }
        btn.classList.add('active');

        // Filter and render orders based on tab
        if (currentTab === 'current') {
            // Show delivered orders with no invoice uploaded
            var currentOrders = ordersData.filter(function(order) {
                return isCurrentOrder(order);
            });
            renderOrders(currentOrders);
            showStats(currentOrders.length);
            // Auto-select all current orders
            setTimeout(function() {
                var checkboxes = document.querySelectorAll('.order-checkbox');
                for (var j = 0; j < checkboxes.length; j++) {
                    checkboxes[j].checked = true;
                }
                selectAllCheckbox.checked = checkboxes.length > 0;
                updateSelectedCount();
            }, 50);
        } else if (currentTab === 'past') {
            // Show orders with invoices uploaded
            var pastOrders = ordersData.filter(function(order) {
                return isPastOrder(order);
            });
            renderOrders(pastOrders);
            showStats(pastOrders.length);
        }
    }

    function isCurrentOrder(order) {
        // Current orders: delivered status with no invoice uploaded
        var status = (order.status || '').toLowerCase().trim();
        var isDelivered = status === 'shipped' || status === 'delivered' || status === 'complete';
        var hasNoInvoice = isNoInvoiceOrder(order);
        return isDelivered && hasNoInvoice;
    }

    function isPastOrder(order) {
        // Past orders: orders with invoice uploaded
        return !isNoInvoiceOrder(order);
    }

    function updateOrderTabCounts() {
        var currentCount = 0;
        var pastCount = 0;
        var noInvoiceCount = 0;
        
        for (var i = 0; i < ordersData.length; i++) {
            if (isCurrentOrder(ordersData[i])) {
                currentCount++;
            } else if (isPastOrder(ordersData[i])) {
                pastCount++;
            }
            
            // Count orders with no invoice
            if (isNoInvoiceOrder(ordersData[i])) {
                noInvoiceCount++;
            }
        }
        
        if (currentOrdersCountEl) {
            currentOrdersCountEl.textContent = currentCount;
        }
        if (pastOrdersCountEl) {
            pastOrdersCountEl.textContent = pastCount;
        }
        if (noInvoiceCountEl) {
            noInvoiceCountEl.textContent = noInvoiceCount;
        }

    }

    function markOrderInvoiceUploaded(orderId) {
        for (var i = 0; i < ordersData.length; i++) {
            if (ordersData[i].order_id === orderId) {
                ordersData[i].invoice_uploaded = true;
                ordersData[i].invoice_status = 'Uploaded';
                break;
            }
        }
        updateOrderTabCounts();
    }

    function isNoInvoiceOrder(order) {
        // Check if order has "No Invoice" status
        // Prioritize the explicit invoice_uploaded flag if available
        
        // If invoice_uploaded flag is explicitly set, use it
        if (order.invoice_uploaded === true) {
            return false;  // Has invoice, so return false (not "no invoice")
        }
        if (order.invoice_uploaded === false) {
            return true;   // No invoice uploaded, so return true
        }
        
        // Fall back to checking invoice_status field
        var invoiceStatus = (order.invoice_status || '').toLowerCase().trim();

        // Check for explicit "uploaded" status
        if (invoiceStatus === 'uploaded' ||
            invoiceStatus === 'invoice' ||
            invoiceStatus === 'invoice uploaded' ||
            invoiceStatus === 'invoice_uploaded' ||
            invoiceStatus === 'invoiceuploaded' ||
            invoiceStatus === 'yes' ||
            invoiceStatus === 'done' ||
            invoiceStatus === 'complete' ||
            invoiceStatus === 'completed' ||
            invoiceStatus === 'submitted' ||
            invoiceStatus === 'sent') {
            return false;
        }

        // Orders with these statuses need invoice upload
        if (invoiceStatus === 'no invoice' ||
            invoiceStatus === 'no_invoice' ||
            invoiceStatus === 'noinvoice' ||
            invoiceStatus === 'invoice not uploaded' ||
            invoiceStatus === 'invoice_not_uploaded' ||
            invoiceStatus === 'invoicenotuploaded' ||
            invoiceStatus === 'pending' ||
            invoiceStatus === 'required' ||
            invoiceStatus === 'missing' ||
            invoiceStatus === 'not uploaded' ||
            invoiceStatus === 'not_uploaded' ||
            invoiceStatus === 'notuploaded' ||
            invoiceStatus === 'no' ||
            invoiceStatus === 'none' ||
            invoiceStatus === 'needed' ||
            invoiceStatus === 'awaiting' ||
            invoiceStatus === '') {
            return true;
        }

        // Default: if invoice_status is empty or not recognized, assume no invoice
        return true;
    }

    function handleDownload(e) {
        var btn = e.target.closest('.btn-download');
        var index = parseInt(btn.getAttribute('data-index'));
        downloadInvoice(index, btn);
    }

    function downloadInvoice(index, btn) {
        var order = ordersData[index];
        if (!order) return;

        // Show loading state
        var originalHTML = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin"><circle cx="12" cy="12" r="10"/></svg>';

        // Request PDF from server
        fetch('/api/invoice/' + order.order_id, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(order)
        })
        .then(function(response) {
            if (!response.ok) {
                throw new Error('Failed to generate invoice');
            }
            return response.blob();
        })
        .then(function(blob) {
            var url = window.URL.createObjectURL(blob);
            var link = document.createElement('a');
            link.href = url;
            link.download = 'invoice-' + order.order_id + '.pdf';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);
        })
        .catch(function(err) {
            showError('Failed to download invoice: ' + err.message);
        })
        .finally(function() {
            btn.disabled = false;
            btn.innerHTML = originalHTML;
        });
    }

    function generateInvoiceDiv(order) {
        var statusClass = order.status.toLowerCase();
        var statusColors = {
            'shipped': 'background:#d1fae5;color:#059669;',
            'pending': 'background:#fef3c7;color:#d97706;',
            'canceled': 'background:#fee2e2;color:#dc2626;',
            'unshipped': 'background:#dbeafe;color:#2563eb;'
        };
        var statusStyle = statusColors[statusClass] || '';

        return '<div style="font-family:Arial,sans-serif;padding:30px;color:#333;width:500px;background:#fff;">' +
            '<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px;padding-bottom:15px;border-bottom:2px solid #232f3e;">' +
            '<div style="font-size:24px;color:#232f3e;font-weight:bold;">INVOICE</div>' +
            '<div style="text-align:right;font-size:12px;">' +
            '<span style="color:#666;">Order:</span> <span style="font-weight:bold;">' + order.order_id + '</span><br>' +
            '<span style="color:#666;">Date:</span> ' + order.purchase_date + '<br>' +
            '<span style="display:inline-block;padding:3px 8px;border-radius:3px;font-size:11px;font-weight:bold;margin-top:5px;' + statusStyle + '">' + order.status + '</span>' +
            '</div></div>' +
            '<div style="margin-bottom:15px;">' +
            '<div style="font-size:11px;color:#666;text-transform:uppercase;margin-bottom:5px;">Ship To</div>' +
            '<div style="font-weight:bold;">' + order.customer_name + '</div>' +
            '<div>' + order.ship_address + '</div>' +
            '<div>' + order.ship_city + ', ' + order.ship_state + ' ' + order.ship_postal + '</div>' +
            '</div>' +
            '<table style="width:100%;border-collapse:collapse;margin:15px 0;">' +
            '<thead><tr>' +
            '<th style="background:#232f3e;color:white;padding:8px 10px;text-align:left;font-size:11px;">Item</th>' +
            '<th style="background:#232f3e;color:white;padding:8px 10px;text-align:right;font-size:11px;">Qty</th>' +
            '<th style="background:#232f3e;color:white;padding:8px 10px;text-align:right;font-size:11px;">Amount</th>' +
            '</tr></thead>' +
            '<tbody><tr>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #eee;">Order Items</td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #eee;text-align:right;">' + order.items_count + '</td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #eee;text-align:right;">' + order.currency + ' ' + order.total_amount + '</td>' +
            '</tr></tbody></table>' +
            '<div style="display:flex;justify-content:flex-end;">' +
            '<div style="width:180px;">' +
            '<div style="display:flex;justify-content:space-between;padding:5px 0;font-size:12px;"><span>Subtotal</span><span>' + order.currency + ' ' + order.total_amount + '</span></div>' +
            '<div style="display:flex;justify-content:space-between;padding:5px 0;font-size:12px;"><span>Shipping</span><span>' + order.currency + ' 0.00</span></div>' +
            '<div style="display:flex;justify-content:space-between;padding:8px 0 5px 0;font-size:14px;font-weight:bold;border-top:1px solid #232f3e;margin-top:5px;"><span>Total</span><span>' + order.currency + ' ' + order.total_amount + '</span></div>' +
            '</div></div>' +
            '<div style="margin-top:20px;text-align:center;color:#888;font-size:11px;padding-top:15px;border-top:1px solid #eee;">Thank you for your order!</div>' +
            '</div>';
    }

    function generateInvoiceHTML(order) {
        var statusClass = order.status.toLowerCase();

        return '<!DOCTYPE html><html><head><title>Invoice - ' + order.order_id + '</title>' +
            '<style>' +
            '* { margin: 0; padding: 0; box-sizing: border-box; }' +
            'body { font-family: Arial, sans-serif; padding: 30px; color: #333; max-width: 600px; margin: 0 auto; font-size: 13px; }' +
            '.header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px; padding-bottom: 15px; border-bottom: 2px solid #232f3e; }' +
            '.title { font-size: 24px; color: #232f3e; font-weight: bold; }' +
            '.order-info { text-align: right; font-size: 12px; }' +
            '.order-info span { color: #666; }' +
            '.order-id { font-weight: bold; font-size: 13px; }' +
            '.row { display: flex; justify-content: space-between; margin-bottom: 15px; }' +
            '.ship-to { flex: 1; }' +
            '.ship-to h3 { font-size: 11px; color: #666; text-transform: uppercase; margin-bottom: 5px; }' +
            '.ship-to p { margin: 2px 0; }' +
            '.customer-name { font-weight: bold; }' +
            '.status { display: inline-block; padding: 3px 8px; border-radius: 3px; font-size: 11px; font-weight: bold; }' +
            '.status-shipped { background: #d1fae5; color: #059669; }' +
            '.status-pending { background: #fef3c7; color: #d97706; }' +
            '.status-canceled { background: #fee2e2; color: #dc2626; }' +
            '.status-unshipped { background: #dbeafe; color: #2563eb; }' +
            'table { width: 100%; border-collapse: collapse; margin: 15px 0; }' +
            'th { background: #232f3e; color: white; padding: 8px 10px; text-align: left; font-size: 11px; }' +
            'td { padding: 8px 10px; border-bottom: 1px solid #eee; }' +
            '.right { text-align: right; }' +
            '.total-section { display: flex; justify-content: flex-end; }' +
            '.total-box { width: 200px; }' +
            '.total-row { display: flex; justify-content: space-between; padding: 5px 0; font-size: 12px; }' +
            '.total-row.final { font-weight: bold; font-size: 14px; border-top: 1px solid #232f3e; margin-top: 5px; padding-top: 8px; }' +
            '.footer { margin-top: 20px; text-align: center; color: #888; font-size: 11px; padding-top: 15px; border-top: 1px solid #eee; }' +
            '</style></head><body>' +
            '<div class="header">' +
            '<div class="title">INVOICE</div>' +
            '<div class="order-info"><span>Order:</span> <span class="order-id">' + order.order_id + '</span><br>' +
            '<span>Date:</span> ' + order.purchase_date + '<br>' +
            '<span class="status status-' + statusClass + '">' + order.status + '</span></div>' +
            '</div>' +
            '<div class="row"><div class="ship-to"><h3>Ship To</h3>' +
            '<p class="customer-name">' + order.customer_name + '</p>' +
            '<p>' + order.ship_address + '</p>' +
            '<p>' + order.ship_city + ', ' + order.ship_state + ' ' + order.ship_postal + '</p>' +
            '</div></div>' +
            '<table><thead><tr><th>Item</th><th class="right">Qty</th><th class="right">Amount</th></tr></thead>' +
            '<tbody><tr><td>Order Items</td><td class="right">' + order.items_count + '</td><td class="right">' + order.currency + ' ' + order.total_amount + '</td></tr></tbody></table>' +
            '<div class="total-section"><div class="total-box">' +
            '<div class="total-row"><span>Subtotal</span><span>' + order.currency + ' ' + order.total_amount + '</span></div>' +
            '<div class="total-row"><span>Shipping</span><span>' + order.currency + ' 0.00</span></div>' +
            '<div class="total-row final"><span>Total</span><span>' + order.currency + ' ' + order.total_amount + '</span></div>' +
            '</div></div>' +
            '<div class="footer">Thank you for your order!</div>' +
            '</body></html>';
    }

    function getStatusClass(status) {
        var s = status.toLowerCase();
        if (s.indexOf('pending') >= 0) return 'status-pending';
        if (s.indexOf('shipped') >= 0) return 'status-shipped';
        if (s.indexOf('canceled') >= 0) return 'status-canceled';
        if (s.indexOf('unshipped') >= 0) return 'status-unshipped';
        return '';
    }

    function setLoading(loading) {
        fetchBtn.disabled = loading;
        btnText.textContent = loading ? 'Loading...' : 'Fetch Orders';
        spinner.classList.toggle('hidden', !loading);
    }

    function showError(message) {
        errorMessage.textContent = message;
        errorMessage.classList.remove('hidden');
    }

    function hideError() {
        errorMessage.classList.add('hidden');
    }

    function showStats(count) {
        orderCount.textContent = count;
        orderStats.classList.remove('hidden');
        updateOrderTabCounts();
    }

    function hideStats() {
        orderStats.classList.add('hidden');
    }

    function escapeHtml(text) {
        if (text === null || text === undefined) return 'N/A';
        var div = document.createElement('div');
        div.textContent = String(text);
        return div.innerHTML;
    }

    function truncateText(text, maxLength) {
        if (text === null || text === undefined) return 'N/A';
        text = String(text);
        if (text.length <= maxLength) {
            return escapeHtml(text);
        }
        return escapeHtml(text.substring(0, maxLength)) + '...';
    }

    // Upload Modal Functions
    function openUploadModal() {
        uploadModal.classList.remove('hidden');
        document.body.style.overflow = 'hidden';
    }

    function closeUploadModal() {
        uploadModal.classList.add('hidden');
        document.body.style.overflow = '';
        resetUploadModal();
    }

    function resetUploadModal() {
        selectedFile = null;
        fileInput.value = '';
        selectedFileDiv.classList.add('hidden');
        dropzone.classList.remove('hidden');
        pasteDataArea.value = '';
        dataFormatSelect.value = 'auto';
        // Reset to first tab
        var tabs = document.querySelectorAll('.tab-btn');
        var contents = document.querySelectorAll('.tab-content');
        for (var i = 0; i < tabs.length; i++) {
            tabs[i].classList.remove('active');
            contents[i].classList.remove('active');
        }
        tabs[0].classList.add('active');
        contents[0].classList.add('active');
    }

    function handleTabClick(e) {
        var targetTab = e.target.getAttribute('data-tab');
        var tabs = document.querySelectorAll('.tab-btn');
        var contents = document.querySelectorAll('.tab-content');

        for (var i = 0; i < tabs.length; i++) {
            tabs[i].classList.remove('active');
        }
        for (var j = 0; j < contents.length; j++) {
            contents[j].classList.remove('active');
        }

        e.target.classList.add('active');
        document.getElementById('tab-' + targetTab).classList.add('active');
    }

    function handleFileSelect(e) {
        var file = e.target.files[0];
        if (file) {
            selectFile(file);
        }
    }

    function selectFile(file) {
        var allowedTypes = ['application/pdf', 'text/xml', 'application/xml', 'text/csv', 'application/json'];
        var allowedExtensions = ['.pdf', '.xml', '.csv', '.json'];
        var fileName = file.name.toLowerCase();
        var isValidExtension = allowedExtensions.some(function(ext) {
            return fileName.endsWith(ext);
        });

        if (!isValidExtension) {
            showError('Invalid file type. Please upload PDF, XML, CSV, or JSON files.');
            return;
        }

        selectedFile = file;
        fileNameSpan.textContent = file.name;
        dropzone.classList.add('hidden');
        selectedFileDiv.classList.remove('hidden');
    }

    function removeSelectedFile() {
        selectedFile = null;
        fileInput.value = '';
        selectedFileDiv.classList.add('hidden');
        dropzone.classList.remove('hidden');
    }

    function handleDragOver(e) {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('drag-over');
    }

    function handleDragLeave(e) {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('drag-over');
    }

    function handleDrop(e) {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('drag-over');

        var files = e.dataTransfer.files;
        if (files.length > 0) {
            selectFile(files[0]);
        }
    }

    function processUpload() {
        var activeTab = document.querySelector('.tab-btn.active').getAttribute('data-tab');

        if (activeTab === 'file') {
            if (!selectedFile) {
                showError('Please select a file to upload.');
                return;
            }
            uploadFile(selectedFile);
        } else {
            var pasteContent = pasteDataArea.value.trim();
            if (!pasteContent) {
                showError('Please paste some data to process.');
                return;
            }
            uploadPastedData(pasteContent, dataFormatSelect.value);
        }
    }

    function uploadFile(file) {
        var formData = new FormData();
        formData.append('file', file);

        setUploadLoading(true);
        hideError();

        fetch('/api/upload', {
            method: 'POST',
            body: formData
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                ordersData = data.orders;
                updateOrderTabCounts();
                
                // Display current orders tab by default
                currentTab = 'current';
                var currentOrders = ordersData.filter(function(order) {
                    return isCurrentOrder(order);
                });
                
                renderOrders(currentOrders);
                showStats(currentOrders.length);
                
                // Update tab button states
                for (var i = 0; i < orderTabBtns.length; i++) {
                    if (orderTabBtns[i].getAttribute('data-tab') === 'current') {
                        orderTabBtns[i].classList.add('active');
                    } else {
                        orderTabBtns[i].classList.remove('active');
                    }
                }
                
                // Auto-select all current orders
                setTimeout(function() {
                    var checkboxes = document.querySelectorAll('.order-checkbox');
                    for (var j = 0; j < checkboxes.length; j++) {
                        checkboxes[j].checked = true;
                    }
                    selectAllCheckbox.checked = checkboxes.length > 0;
                    updateSelectedCount();
                }, 50);
                
                closeUploadModal();
            } else {
                showError(data.error || 'Failed to parse file');
            }
        })
        .catch(function(err) {
            showError('Network error: Could not upload file');
        })
        .finally(function() {
            setUploadLoading(false);
        });
    }

    function uploadPastedData(content, format) {
        setUploadLoading(true);
        hideError();

        fetch('/api/upload', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                content: content,
                format: format
            })
        })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                ordersData = data.orders;
                updateOrderTabCounts();
                
                // Display current orders tab by default
                currentTab = 'current';
                var currentOrders = ordersData.filter(function(order) {
                    return isCurrentOrder(order);
                });
                
                renderOrders(currentOrders);
                showStats(currentOrders.length);
                
                // Update tab button states
                for (var i = 0; i < orderTabBtns.length; i++) {
                    if (orderTabBtns[i].getAttribute('data-tab') === 'current') {
                        orderTabBtns[i].classList.add('active');
                    } else {
                        orderTabBtns[i].classList.remove('active');
                    }
                }
                
                // Auto-select all current orders
                setTimeout(function() {
                    var checkboxes = document.querySelectorAll('.order-checkbox');
                    for (var j = 0; j < checkboxes.length; j++) {
                        checkboxes[j].checked = true;
                    }
                    selectAllCheckbox.checked = checkboxes.length > 0;
                    updateSelectedCount();
                }, 50);
                
                closeUploadModal();
            } else {
                showError(data.error || 'Failed to parse data');
            }
        })
        .catch(function(err) {
            showError('Network error: Could not process data');
        })
        .finally(function() {
            setUploadLoading(false);
        });
    }

    function setUploadLoading(loading) {
        processUploadBtn.disabled = loading;
        if (loading) {
            processUploadBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="spin"><circle cx="12" cy="12" r="10"/></svg> Processing...';
        } else {
            processUploadBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12a9 9 0 11-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/></svg> Process Data';
        }
    }
});
