from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
phone_validator=RegexValidator(r'^\+?[0-9]{10,15}$','Enter a valid mobile number (10–15 digits).')
class Profile(models.Model):
    user=models.OneToOneField(User,on_delete=models.CASCADE)
    full_name=models.CharField(max_length=120)
    mobile=models.CharField(max_length=16,validators=[phone_validator])
    address=models.TextField(max_length=500)
    city=models.CharField(max_length=80)
    state=models.CharField(max_length=80)
    postal_code=models.CharField(max_length=12)
    def __str__(self): return self.full_name
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    class Meta:
        verbose_name_plural = 'Categories'
    def __str__(self): return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/')
    created_at = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)
    def __str__(self): return self.name

class CartItem(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    quantity=models.PositiveIntegerField(default=1)
    class Meta: constraints=[models.UniqueConstraint(fields=['user','product'],name='unique_cart_item')]
    @property
    def subtotal(self): return self.quantity*self.product.price
class Order(models.Model):
    STATUS=[('Pending Payment','Pending Payment'),('Placed','Placed'),('Confirmed','Confirmed'),('Processing','Processing (legacy)'),('Shipped','Shipped'),('Delivered','Delivered'),('Cancelled','Cancelled')]
    user=models.ForeignKey(User,on_delete=models.PROTECT)
    full_name=models.CharField(max_length=120)
    mobile=models.CharField(max_length=16)
    address=models.TextField()
    city=models.CharField(max_length=80)
    state=models.CharField(max_length=80)
    postal_code=models.CharField(max_length=12)
    total=models.DecimalField(max_digits=14, decimal_places=2)
    status=models.CharField(max_length=20,choices=STATUS,default='Placed')
    payment_method=models.CharField(max_length=40,default='Test cash on delivery')
    payment_status=models.CharField(max_length=20,default='COD test',choices=[('COD test','COD test'),('Pending','Pending'),('Paid test','Paid test')])
    razorpay_order_id=models.CharField(max_length=100,blank=True)
    razorpay_payment_id=models.CharField(max_length=100,blank=True,unique=True,null=True,default=None)
    tracking_number=models.CharField(max_length=100,blank=True)
    updated_at=models.DateTimeField(auto_now=True)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return f'Order #{self.pk}'
class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    product=models.ForeignKey(Product,on_delete=models.PROTECT)
    name=models.CharField(max_length=200)
    unit_price=models.DecimalField(max_digits=10, decimal_places=2)
    quantity=models.PositiveIntegerField()
    @property
    def subtotal(self): return self.unit_price*self.quantity
class Notification(models.Model):
    order=models.OneToOneField(Order,on_delete=models.CASCADE)
    message=models.CharField(max_length=250)
    created_at=models.DateTimeField(auto_now_add=True)
    read=models.BooleanField(default=False)
    def __str__(self): return self.message
class WishlistItem(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    class Meta: constraints=[models.UniqueConstraint(fields=['user','product'],name='unique_wishlist_item')]
