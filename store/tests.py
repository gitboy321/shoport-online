from django.test import TestCase,override_settings
from django.contrib.auth.models import User
from django.core import mail
from .models import Category,Product,Profile,Order,CartItem,Notification,WishlistItem
@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',ORDER_NOTIFICATION_EMAIL='owner@example.test')
class ShoppingTest(TestCase):
    def test_full_customer_flow(self):
        product=Product.objects.create(name='Test Shirt',category=Category.objects.create(name='Shirts'),price=799,stock=3,image='products/test.png')
        details={'full_name':'Test Customer','mobile':'9876543210','address':'Example Road','city':'Bengaluru','state':'Karnataka','postal_code':'560001'}
        r=self.client.post('/register/',{**details,'username':'testcustomer','email':'buyer@example.test','password1':'UnusualPass!3821','password2':'UnusualPass!3821'})
        self.assertRedirects(r,'/')
        user=User.objects.get(username='testcustomer')
        self.assertTrue(user.check_password('UnusualPass!3821'))
        self.assertEqual(Profile.objects.get(user=user).mobile,details['mobile'])
        self.assertEqual(self.client.get('/').status_code,200)
        self.client.post(f'/wishlist/{product.pk}/')
        self.assertTrue(WishlistItem.objects.filter(user=user,product=product).exists())
        self.client.post(f'/cart/add/{product.pk}/')
        self.assertEqual(CartItem.objects.get(user=user).quantity,1)
        self.client.post('/logout/')
        self.assertRedirects(self.client.get('/cart/'),'/login/?next=/cart/')
        self.assertTrue(self.client.login(username='testcustomer',password='UnusualPass!3821'))
        self.assertEqual(self.client.get('/checkout/').status_code,200)
        with self.captureOnCommitCallbacks(execute=True):
            r=self.client.post('/checkout/',details)
        self.assertRedirects(r,'/orders/')
        order=Order.objects.get(user=user)
        self.assertEqual(order.total,799)
        self.assertEqual(order.address,details['address'])
        self.assertEqual(order.items.count(),1)
        self.assertTrue(Notification.objects.filter(order=order).exists())
        self.assertEqual(len(mail.outbox),2)
        self.assertEqual(mail.outbox[0].alternatives[0].mimetype, "text/html")
        self.assertEqual(self.client.get(f"/orders/{order.pk}/invoice/").content[:4], b"%PDF")
        self.assertFalse(CartItem.objects.filter(user=user).exists())
        product.refresh_from_db();self.assertEqual(product.stock,2)
        self.assertContains(self.client.get('/orders/'),f'Order #{order.pk}')
        User.objects.create_user('other',password='OtherPass!2921')
        self.client.login(username='other',password='OtherPass!2921')
        self.assertNotContains(self.client.get('/orders/'),f'Order #{order.pk}')
        self.assertEqual(self.client.get('/admin/').status_code,302)
        self.assertEqual(self.client.get(f'/orders/{order.pk}/invoice/').status_code,404)
        self.assertEqual(self.client.get('/dashboard/').status_code,302)
    def test_post_and_stock_limits(self):
        user=User.objects.create_user('buyer',password='UnusualPass!3821')
        self.client.force_login(user)
        p=Product.objects.create(name='Out of stock',category=Category.objects.create(name='Shirts'),price=300,stock=0,image='products/test.png')
        self.assertEqual(self.client.get(f'/cart/add/{p.pk}/').status_code,405)
        self.client.post(f'/cart/add/{p.pk}/')
        self.assertFalse(CartItem.objects.filter(user=user).exists())

    @override_settings(RAZORPAY_KEY_ID='rzp_test_fake',RAZORPAY_KEY_SECRET='dummy_secret')
    def test_razorpay_flow(self):
        from unittest.mock import patch
        import hashlib, hmac
        user=User.objects.create_user('online', email='buyer@example.test',password='TestPass!34567')
        self.client.force_login(user)
        p=Product.objects.create(name='Test product',category=Category.objects.create(name='Electronics'),price='123.45',stock=3,image='products/test.png')
        CartItem.objects.create(user=user,product=p,quantity=1)
        data={'full_name':'Test Buyer','mobile':'9876543210','address':'Example','city':'Bengaluru','state':'Karnataka','postal_code':'560001','payment_method':'razorpay'}
        self.client.post('/checkout/',data)
        order=Order.objects.get(user=user)
        self.assertEqual(order.status,'Pending Payment')
        self.assertEqual(Notification.objects.count(),0)
        self.assertEqual(self.client.get(f'/orders/{order.pk}/invoice/').status_code,400)
        with patch('store.views.payment_client') as client:
            client.return_value.order.create.return_value={'id':'order_test'}
            self.client.post(f'/orders/{order.pk}/pay/')
            order.refresh_from_db()
            self.assertEqual(order.razorpay_order_id,'order_test')
            self.assertEqual(client.return_value.order.create.call_args.args[0]['amount'],12345)
            signed={'razorpay_order_id':'order_test','razorpay_payment_id':'pay_test','razorpay_signature':'wrong'}
            self.assertEqual(self.client.post(f'/orders/{order.pk}/verify/',signed).status_code,400)
            signed['razorpay_signature']=hmac.new(b'dummy_secret',b'order_test|pay_test',hashlib.sha256).hexdigest()
            client.return_value.payment.fetch.return_value={'id':'pay_test','order_id':'order_test','amount':12345,'currency':'INR','status':'authorized'}
            self.client.post(f'/orders/{order.pk}/verify/',signed)
            order.refresh_from_db();self.assertEqual(order.status,'Pending Payment')
            client.return_value.payment.fetch.return_value['status']='captured'
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f'/orders/{order.pk}/verify/',signed)
            order.refresh_from_db();self.assertEqual(order.payment_status,'Paid test')
            self.assertEqual(Notification.objects.count(),1)
            self.assertEqual(len(mail.outbox),2)
            self.client.post(f'/orders/{order.pk}/verify/',signed)
            self.assertEqual(Notification.objects.count(),1)
        staff=User.objects.create_superuser('owner','owner@example.test','TestPass!34567')
        self.client.force_login(staff)
        self.assertContains(self.client.get('/dashboard/'),'Sales dashboard')
