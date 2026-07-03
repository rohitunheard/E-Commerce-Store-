from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from shop.models import Product, Order, OrderItem

class ShopTestCases(TestCase):
    def setUp(self):
        # Create test products
        self.keyboard = Product.objects.create(
            name='Test Keyboard',
            description='Mechanical keyboard tests description',
            price=150.00,
            stock=5,
            category='keyboards',
            image_filename='keyboard.jpg'
        )
        self.headphones = Product.objects.create(
            name='Test Headphones',
            description='Noise cancelling headset tests',
            price=200.00,
            stock=10,
            category='audio',
            image_filename='headphones.jpg'
        )
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            password='testpassword123',
            email='test@example.com'
        )

    def test_product_list_view(self):
        url = reverse('product_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Keyboard')
        self.assertContains(response, 'Test Headphones')

        # Test search
        response = self.client.get(url, {'search': 'Noise'})
        self.assertContains(response, 'Test Headphones')
        self.assertNotContains(response, 'Test Keyboard')

        # Test category filter
        response = self.client.get(url, {'category': 'keyboards'})
        self.assertContains(response, 'Test Keyboard')
        self.assertNotContains(response, 'Test Headphones')

    def test_product_detail_view(self):
        url = reverse('product_detail', args=[self.keyboard.slug])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Keyboard')
        self.assertContains(response, '$150.00')

    def test_cart_operations(self):
        # Add to cart
        url_add = reverse('cart_add')
        response = self.client.post(url_add, {'product_id': self.keyboard.id, 'quantity': 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session['cart'][str(self.keyboard.id)], 2)

        # Update cart
        url_update = reverse('cart_update')
        response = self.client.post(url_update, {'product_id': self.keyboard.id, 'quantity': 4})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session['cart'][str(self.keyboard.id)], 4)

        # Update cart with more than stock (should fail)
        response = self.client.post(url_update, {'product_id': self.keyboard.id, 'quantity': 10})
        self.assertEqual(response.status_code, 400) # Bad request due to stock limits

        # Remove from cart
        url_remove = reverse('cart_remove')
        response = self.client.post(url_remove, {'product_id': self.keyboard.id})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(str(self.keyboard.id), self.client.session['cart'])

    def test_user_authentication(self):
        # Register
        url_register = reverse('register')
        response = self.client.post(url_register, {
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'newpassword',
            'confirm_password': 'newpassword'
        })
        self.assertEqual(response.status_code, 302) # Redirects to home
        self.assertTrue(User.objects.filter(username='newuser').exists())

        # Login
        url_login = reverse('login')
        response = self.client.post(url_login, {
            'username': 'testuser',
            'password': 'testpassword123'
        })
        self.assertEqual(response.status_code, 302)

    def test_checkout_and_stock_deduction(self):
        # Force login
        self.client.login(username='testuser', password='testpassword123')

        # Add item to cart
        session = self.client.session
        session['cart'] = {str(self.keyboard.id): 2}
        session.save()

        # Perform checkout
        url_checkout = reverse('checkout')
        response = self.client.post(url_checkout, {
            'name': 'Test User',
            'email': 'testuser@example.com',
            'shipping_address': '123 Test Lane',
            'city': 'Testville',
            'zip_code': '99999'
        })
        self.assertEqual(response.status_code, 302) # Redirect to confirmation

        # Verify stock was decremented (5 - 2 = 3)
        self.keyboard.refresh_from_db()
        self.assertEqual(self.keyboard.stock, 3)

        # Verify order was created
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.total_price, 300.00)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().quantity, 2)

