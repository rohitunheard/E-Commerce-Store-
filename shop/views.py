from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db import transaction
from .models import Product, Order, OrderItem

def product_list(request):
    products = Product.objects.filter(is_active=True)
    
    # Search filter
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(name__icontains=search_query) | products.filter(description__icontains=search_query)
        
    # Category filter
    category = request.GET.get('category', '')
    if category:
        products = products.filter(category=category)
        
    # Sorting
    sort_by = request.GET.get('sort', '')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
        
    categories = Product.CATEGORY_CHOICES
    
    context = {
        'products': products,
        'categories': categories,
        'selected_category': category,
        'search_query': search_query,
        'sort_by': sort_by,
    }
    return render(request, 'shop/product_list.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    context = {
        'product': product,
    }
    return render(request, 'shop/product_detail.html', context)

def cart_detail(request):
    # This renders the full cart page
    return render(request, 'shop/cart.html')

@require_POST
def cart_add(request):
    product_id = request.POST.get('product_id')
    quantity = int(request.POST.get('quantity', 1))
    
    product = get_object_or_404(Product, id=product_id)
    
    # Validate stock
    if product.stock < quantity:
        return JsonResponse({
            'success': False,
            'message': f"Only {product.stock} items remaining in stock."
        }, status=400)
        
    cart = request.session.get('cart', {})
    cart[product_id] = cart.get(product_id, 0) + quantity
    
    # Check again if total added is more than stock
    if cart[product_id] > product.stock:
        cart[product_id] = product.stock
        request.session['cart'] = cart
        return JsonResponse({
            'success': True,
            'cart_count': sum(cart.values()),
            'message': f"Adjusted to max stock of {product.stock}."
        })
        
    request.session['cart'] = cart
    return JsonResponse({
        'success': True,
        'cart_count': sum(cart.values()),
        'message': f"Added {product.name} to cart!"
    })

@require_POST
def cart_update(request):
    product_id = request.POST.get('product_id')
    quantity = int(request.POST.get('quantity', 1))
    
    product = get_object_or_404(Product, id=product_id)
    
    if quantity <= 0:
        cart = request.session.get('cart', {})
        if product_id in cart:
            del cart[product_id]
        request.session['cart'] = cart
        return JsonResponse({
            'success': True,
            'cart_count': sum(cart.values()),
            'message': "Item removed from cart."
        })
        
    if product.stock < quantity:
        return JsonResponse({
            'success': False,
            'message': f"Insufficient stock. Only {product.stock} left."
        }, status=400)
        
    cart = request.session.get('cart', {})
    cart[product_id] = quantity
    request.session['cart'] = cart
    
    # Calculate cart total for response
    total_price = 0
    subtotal = product.price * quantity
    product_ids = [int(pid) for pid in cart.keys() if pid.isdigit()]
    products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
    for pid, qty in cart.items():
        pid_int = int(pid)
        if pid_int in products:
            total_price += products[pid_int].price * qty
            
    return JsonResponse({
        'success': True,
        'cart_count': sum(cart.values()),
        'subtotal': float(subtotal),
        'total': float(total_price),
        'message': "Cart updated successfully."
    })

@require_POST
def cart_remove(request):
    product_id = request.POST.get('product_id')
    cart = request.session.get('cart', {})
    if product_id in cart:
        del cart[product_id]
    request.session['cart'] = cart
    
    # Calculate total
    total_price = 0
    product_ids = [int(pid) for pid in cart.keys() if pid.isdigit()]
    products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
    for pid, qty in cart.items():
        pid_int = int(pid)
        if pid_int in products:
            total_price += products[pid_int].price * qty
            
    return JsonResponse({
        'success': True,
        'cart_count': sum(cart.values()),
        'total': float(total_price),
        'message': "Item removed."
    })

@login_required(login_url='auth')
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect('product_list')
        
    # Get products
    product_ids = [int(pid) for pid in cart.keys() if pid.isdigit()]
    products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
    
    # Double check stock
    for pid, qty in cart.items():
        pid_int = int(pid)
        if pid_int not in products or products[pid_int].stock < qty:
            p_name = products[pid_int].name if pid_int in products else "product"
            messages.error(request, f"Sorry, {p_name} is out of stock or does not have enough inventory.")
            return redirect('cart_detail')
            
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        shipping_address = request.POST.get('shipping_address')
        city = request.POST.get('city')
        zip_code = request.POST.get('zip_code')
        
        if not (name and email and shipping_address and city and zip_code):
            messages.error(request, "Please fill in all shipping fields.")
            return redirect('checkout')
            
        try:
            with transaction.atomic():
                # Re-verify stock with lock to prevent race conditions
                db_products = {p.id: p for p in Product.objects.select_for_update().filter(id__in=product_ids)}
                for pid, qty in cart.items():
                    pid_int = int(pid)
                    if db_products[pid_int].stock < qty:
                        raise ValueError(f"Insufficient stock for {db_products[pid_int].name}.")
                
                # Compute total price
                total_price = 0
                for pid, qty in cart.items():
                    pid_int = int(pid)
                    total_price += db_products[pid_int].price * qty
                    
                # Create Order
                order = Order.objects.create(
                    user=request.user,
                    name=name,
                    email=email,
                    shipping_address=shipping_address,
                    city=city,
                    zip_code=zip_code,
                    total_price=total_price,
                    status='Paid'  # Mock payment success immediately
                )
                
                # Create Order Items and update stock
                for pid, qty in cart.items():
                    pid_int = int(pid)
                    product = db_products[pid_int]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        price=product.price,
                        quantity=qty
                    )
                    product.stock -= qty
                    product.save()
                    
                # Clear session cart
                request.session['cart'] = {}
                messages.success(request, "Order placed successfully!")
                return redirect('order_confirmation', order_id=order.id)
                
        except Exception as e:
            messages.error(request, f"An error occurred during checkout: {str(e)}")
            return redirect('checkout')
            
    return render(request, 'shop/checkout.html')

@login_required(login_url='auth')
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'shop/order_confirmation.html', {'order': order})

def register_view(request):
    if request.user.is_authenticated:
        return redirect('product_list')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if not (username and password and confirm_password):
            messages.error(request, "All fields are required.")
        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            login(request, user)
            messages.success(request, f"Welcome {username}! Your account was created successfully.")
            return redirect('product_list')
            
    return redirect('auth')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('product_list')
        
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            next_url = request.GET.get('next', 'product_list')
            return redirect(next_url)
        else:
            messages.error(request, "Invalid username or password.")
            
    return redirect('auth')

def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('product_list')

def auth_page(request):
    if request.user.is_authenticated:
        return redirect('product_list')
    # Displays login/register combined tab interface
    return render(request, 'shop/auth.html')

@login_required(login_url='auth')
def profile_view(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/profile.html', {'orders': orders})
