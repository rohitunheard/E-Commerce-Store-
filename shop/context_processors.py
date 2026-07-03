from .models import Product

def cart_processor(request):
    cart = request.session.get('cart', {})
    # cart is a dict: {product_id_str: quantity}
    total_quantity = sum(cart.values())
    
    # We can also fetch the actual products and compute the total price if needed
    cart_items = []
    total_price = 0
    if cart:
        product_ids = [int(pid) for pid in cart.keys() if pid.isdigit()]
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
        for pid, qty in cart.items():
            product_id = int(pid)
            if product_id in products:
                product = products[product_id]
                subtotal = product.price * qty
                total_price += subtotal
                cart_items.append({
                    'product': product,
                    'quantity': qty,
                    'subtotal': subtotal
                })
                
    return {
        'global_cart_count': total_quantity,
        'global_cart_items': cart_items,
        'global_cart_total': total_price
    }
