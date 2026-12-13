from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from django.db import transaction
from django.db.models import F
from django.views.decorators.http import require_POST
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from .models import Product,Profile,CartItem,Order,OrderItem,Notification
from .forms import RegistrationForm,ProfileForm
import logging
logger=logging.getLogger(__name__)
def home(request):
    products=Product.objects.filter(active=True).select_related('category')
    from .models import Category
    categories=Category.objects.order_by('name').values_list('name',flat=True)
    q=request.GET.get('q','').strip(); category=request.GET.get('category','')
    if q: products=products.filter(name__icontains=q)
    if category: products=products.filter(category__name=category)
    sort=request.GET.get('sort','')
    products=products.order_by('price' if sort=='low' else '-price' if sort=='high' else 'id')
    return render(request,'store/home.html',dict(products=products,categories=categories,q=q,category=category,sort=sort))
def product(request,pk):
    return render(request,'store/product.html',{'product':get_object_or_404(Product,pk=pk,active=True)})
def register(request):
    f=RegistrationForm(request.POST or None); p=ProfileForm(request.POST or None)
    if request.method=='POST' and f.is_valid() and p.is_valid():
        with transaction.atomic():
            user=f.save(); profile=p.save(commit=False);profile.user=user;profile.save()
        login(request,user);return redirect('home')
    return render(request,'store/register.html',{'form':f,'profile':p})
@login_required
def account(request):
    profile=Profile.objects.filter(user=request.user).first()
    f=ProfileForm(request.POST or None,instance=profile)
    if request.method=='POST' and f.is_valid():
        p=f.save(commit=False);p.user=request.user;p.save();messages.success(request,'Delivery details saved.');return redirect('account')
    return render(request,'store/account.html',{'form':f})
@login_required
@require_POST
def add(request,pk):
    product=get_object_or_404(Product,pk=pk,active=True)
    with transaction.atomic():
        item,created=CartItem.objects.get_or_create(user=request.user,product=product,defaults={'quantity':1}) if product.stock else (None,False)
        if not item: messages.error(request,'This item is out of stock.')
        elif not created:
            if item.quantity>=min(product.stock,99): messages.error(request,'Available stock limit reached.')
            else: item.quantity+=1;item.save(update_fields=['quantity'])
        else: messages.success(request,'Added to your bag.')
    return redirect('checkout' if request.POST.get('buy') else 'cart')
@login_required
@require_POST
def update(request,pk):
    item=get_object_or_404(CartItem,pk=pk,user=request.user)
    try: q=0 if request.POST.get('remove') else int(request.POST.get('quantity','1'))
    except ValueError: q=-1
    if q==0:item.delete()
    elif 1<=q<=min(item.product.stock,99):item.quantity=q;item.save(update_fields=['quantity'])
    else:messages.error(request,'Invalid quantity or insufficient stock.')
    return redirect('cart')
def cart_data(user):
    items=list(CartItem.objects.filter(user=user).select_related('product'))
    return items,sum(x.subtotal for x in items)
@login_required
def cart(request):
    items,total=cart_data(request.user)
    return render(request,'store/cart.html',dict(items=items,total=total))
def notify(order):
    # Both emails use the saved order, not client-submitted prices.
    for role, recipient in [('admin', getattr(settings, 'ORDER_NOTIFICATION_EMAIL', '')), ('customer', order.user.email)]:
        if not recipient:
            continue
        try:
            subject = f"Shoport | {'New test order' if role == 'admin' else 'Test order confirmation'} #{order.pk}"
            html = render_to_string('store/email_order.html', {'order': order, 'role': role})
            # A deliberate plain-text alternative for accessibility and email clients.
            items = "\n".join(f"{x.name} × {x.quantity} — INR {x.subtotal}" for x in order.items.all())
            plain = f"{subject}\n{items}\nTotal INR {order.total}\nPayment: {order.payment_method} ({order.payment_status})\nThis is a test order; no shipment or real charge."
            mail = EmailMultiAlternatives(subject, plain, settings.DEFAULT_FROM_EMAIL, [recipient])
            mail.attach_alternative(html, 'text/html')
            mail.send(fail_silently=False)
        except Exception:
            logger.exception("Shoport %s notification failed; order remains saved.", role)

@login_required
def checkout(request):
    items,total=cart_data(request.user)
    if not items:messages.info(request,'Your bag is empty.');return redirect('cart')
    profile=Profile.objects.filter(user=request.user).first()
    form=ProfileForm(request.POST or None,instance=profile)
    online_enabled = payment_enabled()
    if request.method=='POST' and form.is_valid():
        online = request.POST.get('payment_method') == 'razorpay'
        if online and not online_enabled:
            messages.error(request, 'Razorpay test mode is not configured.'); return redirect('checkout')
        try:
            with transaction.atomic():
                items,total=cart_data(request.user)
                if not items:raise ValueError('Your bag is empty.')
                p=form.save(commit=False);p.user=request.user;p.save()
                for item in items:
                    changed=Product.objects.filter(pk=item.product_id,active=True,stock__gte=item.quantity).update(stock=F('stock')-item.quantity)
                    if not changed:raise ValueError(f'{item.product.name} is no longer available in that quantity.')
                order=Order.objects.create(user=request.user,total=total,status='Pending Payment' if online else 'Placed',payment_method='Razorpay test' if online else 'Test cash on delivery',payment_status='Pending' if online else 'COD test',**{k:getattr(p,k) for k in ['full_name','mobile','address','city','state','postal_code']})
                OrderItem.objects.bulk_create([OrderItem(order=order,product=x.product,name=x.product.name,unit_price=x.product.price,quantity=x.quantity) for x in items])
                CartItem.objects.filter(user=request.user).delete()
                if not online:
                    Notification.objects.create(order=order,message=f'New test order #{order.pk} — ₹{total}')
                    transaction.on_commit(lambda:notify(order))
            if online:
                return redirect('pay', pk=order.pk)
            messages.success(request,f'Test order #{order.pk} placed successfully.');return redirect('orders')
        except ValueError as e:messages.error(request,str(e))
    return render(request,'store/checkout.html',dict(form=form,items=items,total=total,online_enabled=online_enabled))
@login_required
def orders(request):
    orders = list(Order.objects.filter(user=request.user).prefetch_related('items').order_by('-created_at'))
    stages = ['Placed', 'Confirmed', 'Shipped', 'Delivered']
    for order in orders:
        current = 'Confirmed' if order.status == 'Processing' else order.status
        idx = stages.index(current) if current in stages else -1
        order.steps = [(step, 'complete' if i < idx else 'current' if i == idx else 'waiting') for i, step in enumerate(stages)]
    return render(request,'store/orders.html',{'orders':orders})
@login_required
def wishlist(request):
    from .models import WishlistItem
    return render(request,'store/wishlist.html',{'items':WishlistItem.objects.filter(user=request.user,product__active=True).select_related('product')})
@login_required
@require_POST
def wish_toggle(request,pk):
    from .models import WishlistItem
    p=get_object_or_404(Product,pk=pk,active=True)
    item,created=WishlistItem.objects.get_or_create(user=request.user,product=p)
    if not created:item.delete();messages.info(request,'Removed from wishlist.')
    else:messages.success(request,'Added to wishlist.')
    return redirect('wishlist')

# --- Provider checkout: only Razorpay test credentials are accepted. ---
import hmac
import hashlib
import razorpay
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, Count
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from django.db.models.functions import TruncDate
from django.utils.html import escape
from io import BytesIO

def payment_enabled():
    return bool(getattr(settings,'RAZORPAY_KEY_ID','').startswith('rzp_test_') and getattr(settings,'RAZORPAY_KEY_SECRET',''))

def payment_client():
    if not payment_enabled():
        raise RuntimeError('Razorpay test credentials are not configured.')
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

@login_required
def pay(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.payment_status != 'Pending' or order.status != 'Pending Payment':
        return redirect('orders')
    if not payment_enabled():
        messages.error(request,'Test payment is not configured. Your pending order is saved.')
        return redirect('orders')
    if request.method == 'POST':
        try:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(pk=pk,user=request.user)
                if order.status != 'Pending Payment' or order.payment_status != 'Pending':
                    return redirect('orders')
                if not order.razorpay_order_id:
                    data = payment_client().order.create({'amount': int(order.total * 100), 'currency': 'INR', 'receipt': f'shoport-{order.pk}'})
                    order.razorpay_order_id = data['id']
                    order.save(update_fields=['razorpay_order_id','updated_at'])
        except Exception:
            logger.exception('Could not initialize Razorpay test checkout')
            messages.error(request,'Could not initialize payment. Retry this pending order; do not create a new order.')
    return render(request,'store/pay.html',{'order':order,'key_id':settings.RAZORPAY_KEY_ID,'amount':int(order.total*100)})

@login_required
@require_POST
def verify_payment(request,pk):
    order = get_object_or_404(Order,pk=pk,user=request.user)
    oid = request.POST.get('razorpay_order_id','')
    pid = request.POST.get('razorpay_payment_id','')
    sig = request.POST.get('razorpay_signature','')
    if order.payment_status == 'Paid test':
        return redirect('orders')
    if order.status != 'Pending Payment' or not payment_enabled() or not oid or not pid or oid != order.razorpay_order_id:
        return HttpResponse('Invalid payment reference.',status=400)
    expected = hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), f'{oid}|{pid}'.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,sig):
        return HttpResponse('Invalid payment signature.',status=400)
    try:
        payment = payment_client().payment.fetch(pid)
        if not confirm_payment(order,payment):
            messages.error(request,'Payment is not confirmed as captured. Check the test dashboard before retrying.')
            return redirect('pay',pk=pk)
        messages.success(request,'Test payment verified. Your order is placed.')
        return redirect('orders')
    except Exception:
        logger.exception('Razorpay verification failed')
        messages.error(request,'Could not verify payment yet. Check payment status before retrying.')
        return redirect('pay',pk=pk)

def confirm_payment(order,payment):
    """Accept only captured, exact-amount, unrefunded payments from the provider API."""
    if (payment.get('order_id') != order.razorpay_order_id or payment.get('amount') != int(order.total*100)
        or payment.get('currency') != 'INR' or payment.get('status') != 'captured'
        or payment.get('amount_refunded',0) != 0 or not payment.get('id')):
        return False
    with transaction.atomic():
        updated=Order.objects.filter(pk=order.pk,payment_status='Pending',status='Pending Payment',razorpay_order_id=order.razorpay_order_id).update(
            razorpay_payment_id=payment['id'],payment_status='Paid test',status='Placed',updated_at=timezone.now())
        if updated:
            order.refresh_from_db()
            Notification.objects.get_or_create(order=order,defaults={'message':f'New test order #{order.pk} — INR {order.total}'})
            transaction.on_commit(lambda:notify(order))
        else:
            order.refresh_from_db()
    return order.payment_status=='Paid test'

@login_required
@require_POST
def reconcile_payment(request,pk):
    order=get_object_or_404(Order,pk=pk,user=request.user)
    if order.payment_status=='Paid test':
        return redirect('orders')
    if order.status!='Pending Payment' or not payment_enabled() or not order.razorpay_order_id:
        return redirect('orders')
    try:
        payments=payment_client().order.payments(order.razorpay_order_id).get('items',[])
        for payment in payments:
            if confirm_payment(order,payment):
                messages.success(request,'Test payment verified. Your order is placed.')
                return redirect('orders')
        messages.info(request,'No captured test payment found. If a payment is authorized, wait for capture before retrying.')
    except Exception:
        logger.exception('Payment reconciliation failed')
        messages.error(request,'Unable to check payment status. Retry later.')
    return redirect('pay',pk=pk)

@login_required
def invoice(request,pk):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    order = get_object_or_404(Order,pk=pk,user=request.user)
    if order.payment_status=='Pending' or order.status=='Cancelled':
        return HttpResponse('Receipt is not available for pending or cancelled orders.',status=400)
    buffer=BytesIO()
    styles=getSampleStyleSheet()
    doc=SimpleDocTemplate(buffer,leftMargin=20*mm,rightMargin=20*mm,topMargin=18*mm,bottomMargin=18*mm)
    fmt=lambda x: Paragraph(str(escape(x)),styles['BodyText'])
    content=[Paragraph('SH OPORT.',styles['Title']),Paragraph(f'Test order invoice / receipt #{order.pk}',styles['Heading2']),
             fmt('Not a tax invoice. Test transaction only. No real payment or shipment.'),
             Spacer(1,8*mm),fmt(f'Date: {order.created_at:%d %b %Y}'),fmt(f'Customer: {order.full_name}'),
             fmt(f'Delivery: {order.address}, {order.city}, {order.state} {order.postal_code}'),
             fmt(f'Payment: {order.payment_method} — {order.payment_status}'),Spacer(1,5*mm)]
    rows=[['Product','Qty','Unit (INR)','Total (INR)']]
    for item in order.items.all():
        rows.append([fmt(item.name),str(item.quantity),f'{item.unit_price:.2f}',f'{item.subtotal:.2f}'])
    rows.append(['TOTAL','','',f'{order.total:.2f}'])
    table=Table(rows,colWidths=[78*mm,15*mm,36*mm,38*mm],repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#173c30')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-2),[colors.white,colors.HexColor('#edf3ed')]),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8),('VALIGN',(0,0),(-1,-1),'TOP'),('ALIGN',(1,1),(-1,-1),'RIGHT'),('FONTNAME',(0,-1),(-1,-1),'Helvetica-Bold'),('LINEABOVE',(0,-1),(-1,-1),1,colors.HexColor('#173c30'))]))
    content.append(table)
    doc.build(content)
    response=HttpResponse(buffer.getvalue(),content_type='application/pdf')
    response['Content-Disposition']=f'attachment; filename="Shoport-order-{order.pk}.pdf"'
    response['Cache-Control']='private, no-store'
    return response

@staff_member_required
def dashboard(request):
    placed=Order.objects.exclude(status__in=['Pending Payment','Cancelled'])
    stats=placed.aggregate(booked=Sum('total'),count=Count('id'),customers=Count('user',distinct=True))
    paid=placed.filter(payment_status='Paid test').aggregate(total=Sum('total'))['total'] or 0
    top=list(OrderItem.objects.filter(order__in=placed).values('name').annotate(units=Sum('quantity')).order_by('-units','name')[:8])
    daily=list(placed.annotate(day=TruncDate('created_at')).values('day').annotate(total=Sum('total')).order_by('-day')[:14])[::-1]
    max_units=max([x['units'] for x in top],default=1)
    max_total=max([x['total'] for x in daily],default=1) or 1
    for x in top:x['percent']=float(x['units']/max_units*100)
    for x in daily:x['percent']=float(x['total']/max_total*100)
    return render(request,'store/dashboard.html',{'stats':stats,'paid':paid,'top':top,'daily':daily,'pending':Order.objects.filter(status='Pending Payment').count(),'recent':placed.order_by('-created_at')[:10]})
