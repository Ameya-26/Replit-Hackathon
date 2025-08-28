// Enhanced functionality for Swaas medical app

document.addEventListener('DOMContentLoaded', function() {
    // Initialize components
    initializeImagePreview();
    initializeFormValidation();
    initializeLoadingStates();
    initializeTooltips();
    
    // Auto-hide alerts after 5 seconds
    setTimeout(function() {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

// Image preview functionality
function initializeImagePreview() {
    const imageInput = document.getElementById('prescription_image');
    const imagePreview = document.getElementById('imagePreview');
    const previewImg = document.getElementById('previewImg');
    
    if (imageInput) {
        imageInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            
            if (file) {
                // Validate file type
                const allowedTypes = ['image/png', 'image/jpg', 'image/jpeg', 'image/gif', 'image/bmp', 'image/webp'];
                if (!allowedTypes.includes(file.type)) {
                    showAlert('Please select a valid image file (PNG, JPG, JPEG, GIF, BMP, WEBP)', 'danger');
                    imageInput.value = '';
                    return;
                }
                
                // Validate file size (16MB max)
                const maxSize = 16 * 1024 * 1024; // 16MB in bytes
                if (file.size > maxSize) {
                    showAlert('File size must be less than 16MB', 'danger');
                    imageInput.value = '';
                    return;
                }
                
                // Show preview
                const reader = new FileReader();
                reader.onload = function(e) {
                    previewImg.src = e.target.result;
                    imagePreview.style.display = 'block';
                };
                reader.readAsDataURL(file);
            } else {
                imagePreview.style.display = 'none';
            }
        });
    }
}

// Form validation
function initializeFormValidation() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
                showAlert('Please fill in all required fields correctly', 'danger');
            }
            form.classList.add('was-validated');
        });
    });
    
    // Real-time validation for medicine name input
    const medicineInput = document.getElementById('medicine_name');
    if (medicineInput) {
        medicineInput.addEventListener('input', function(e) {
            const value = e.target.value.trim();
            const isValid = value.length >= 2;
            
            if (value.length > 0 && !isValid) {
                e.target.setCustomValidity('Medicine name must be at least 2 characters long');
            } else {
                e.target.setCustomValidity('');
            }
        });
    }
}

// Loading states for forms
function initializeLoadingStates() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            if (form.checkValidity()) {
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    const originalText = submitBtn.innerHTML;
                    const loadingText = submitBtn.id === 'uploadBtn' 
                        ? '<i class="fas fa-spinner fa-spin me-2"></i>Analyzing Prescription...'
                        : '<i class="fas fa-spinner fa-spin me-2"></i>Searching...';
                    
                    submitBtn.innerHTML = loadingText;
                    submitBtn.disabled = true;
                    submitBtn.classList.add('loading');
                    
                    // Re-enable button after 30 seconds as fallback
                    setTimeout(function() {
                        submitBtn.innerHTML = originalText;
                        submitBtn.disabled = false;
                        submitBtn.classList.remove('loading');
                    }, 30000);
                }
            }
        });
    });
}

// Initialize tooltips for better UX
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Utility function to show alerts
function showAlert(message, type = 'info') {
    const alertContainer = document.querySelector('.container > .row > .col-lg-8, .container');
    if (!alertContainer) return;
    
    const alertElement = document.createElement('div');
    alertElement.className = `alert alert-${type} alert-dismissible fade show`;
    alertElement.innerHTML = `
        <i class="fas fa-${type === 'danger' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Insert alert at the top
    alertContainer.insertBefore(alertElement, alertContainer.firstChild);
    
    // Auto-hide after 5 seconds
    setTimeout(function() {
        const bsAlert = new bootstrap.Alert(alertElement);
        bsAlert.close();
    }, 5000);
}

// Enhanced keyboard navigation
document.addEventListener('keydown', function(e) {
    // Allow Enter to submit forms when focused on inputs
    if (e.key === 'Enter' && e.target.tagName === 'INPUT') {
        const form = e.target.closest('form');
        if (form) {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn && !submitBtn.disabled) {
                form.requestSubmit();
            }
        }
    }
    
    // Allow Escape to clear file input
    if (e.key === 'Escape') {
        const fileInput = document.getElementById('prescription_image');
        const imagePreview = document.getElementById('imagePreview');
        if (fileInput && fileInput.value) {
            fileInput.value = '';
            if (imagePreview) {
                imagePreview.style.display = 'none';
            }
        }
    }
});

// Add smooth scrolling for better UX
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Handle table responsiveness
function handleTableResponsiveness() {
    const tables = document.querySelectorAll('.table-responsive');
    tables.forEach(function(table) {
        if (table.scrollWidth > table.clientWidth) {
            table.setAttribute('title', 'Scroll horizontally to see more data');
        }
    });
}

// Initialize table responsiveness on window resize
window.addEventListener('resize', handleTableResponsiveness);
handleTableResponsiveness();

// Add copy functionality for medicine names
document.addEventListener('click', function(e) {
    if (e.target.closest('.fw-semibold') && e.target.closest('table')) {
        const medicineName = e.target.textContent.trim();
        if (navigator.clipboard) {
            navigator.clipboard.writeText(medicineName).then(function() {
                showAlert(`Copied "${medicineName}" to clipboard`, 'success');
            }).catch(function() {
                // Fallback for older browsers
                const textArea = document.createElement('textarea');
                textArea.value = medicineName;
                document.body.appendChild(textArea);
                textArea.select();
                document.execCommand('copy');
                document.body.removeChild(textArea);
                showAlert(`Copied "${medicineName}" to clipboard`, 'success');
            });
        }
    }
});

// Enhanced error handling for network issues
window.addEventListener('online', function() {
    showAlert('Connection restored', 'success');
});

window.addEventListener('offline', function() {
    showAlert('No internet connection. Please check your network and try again.', 'warning');
});
