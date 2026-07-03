// Global Shopping Cart AJAX operations and Visual Effects

document.addEventListener("DOMContentLoaded", function() {
    // Intercept standard add to cart forms for AJAX processing
    const addToCartForms = document.querySelectorAll('.ajax-add-to-cart-form');
    
    addToCartForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalBtnHtml = submitBtn.innerHTML;
            
            // Visual loading state
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Adding...';
            submitBtn.disabled = true;
            
            const formData = new FormData(form);
            
            fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => { throw err; });
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    // Update header badge
                    const badge = document.getElementById('cart-badge');
                    if (badge) {
                        badge.innerText = data.cart_count;
                        badge.classList.remove('animate-pop');
                        void badge.offsetWidth; // Trigger reflow for animation
                        badge.classList.add('animate-pop');
                    }
                    showJsToast(data.message, "success");
                }
            })
            .catch(error => {
                console.error('Cart error:', error);
                const msg = error.message || "Could not add item to cart.";
                showJsToast(msg, "error");
            })
            .finally(() => {
                submitBtn.innerHTML = originalBtnHtml;
                submitBtn.disabled = false;
            });
        });
    });
    
    // Auto-dismiss standard backend alerts/messages after 5 seconds
    const backendToasts = document.querySelectorAll('.toast-message');
    backendToasts.forEach(toast => {
        setTimeout(() => {
            dismissToast(toast);
        }, 5000);
    });
});

// Display client-side custom Toast Alert
function showJsToast(message, type = 'success') {
    const container = document.getElementById('js-toast-container');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = `toast-message ${type}`;
    
    let iconClass = 'fa-solid fa-circle-info';
    if (type === 'success') iconClass = 'fa-solid fa-circle-check';
    if (type === 'error') iconClass = 'fa-solid fa-circle-exclamation';
    
    toast.innerHTML = `
        <div class="toast-content">
            <i class="${iconClass} toast-icon"></i>
            <span>${message}</span>
        </div>
        <button class="toast-close">&times;</button>
    `;
    
    container.appendChild(toast);
    
    // Wire close button
    const closeBtn = toast.querySelector('.toast-close');
    closeBtn.addEventListener('click', () => dismissToast(toast));
    
    // Auto remove
    setTimeout(() => {
        dismissToast(toast);
    }, 4000);
}

function dismissToast(toast) {
    toast.classList.add('fade-out');
    toast.addEventListener('transitionend', () => {
        toast.remove();
    });
}
