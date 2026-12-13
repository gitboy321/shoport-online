from django.urls import path
from django.contrib.auth import views as auth
from . import views
urlpatterns=[
path('orders/<int:pk>/reconcile/',views.reconcile_payment,name='reconcile_payment'),
path('orders/<int:pk>/invoice/',views.invoice,name='invoice'),path('orders/<int:pk>/pay/',views.pay,name='pay'),path('orders/<int:pk>/verify/',views.verify_payment,name='verify_payment'),path('dashboard/',views.dashboard,name='dashboard'),
path('',views.home,name='home'),path('register/',views.register,name='register'),
path('login/',auth.LoginView.as_view(template_name='store/login.html'),name='login'),
path('logout/',auth.LogoutView.as_view(),name='logout'),
path('account/',views.account,name='account'),path('cart/',views.cart,name='cart'),
path('cart/add/<int:pk>/',views.add,name='add'),path('cart/update/<int:pk>/',views.update,name='update'),
path('checkout/',views.checkout,name='checkout'),path('orders/',views.orders,name='orders'),
path('wishlist/',views.wishlist,name='wishlist'),path('wishlist/<int:pk>/',views.wish_toggle,name='wish_toggle'),path('product/<int:pk>/',views.product,name='product'),]
