from django.contrib import admin
from django import forms
from .models import Category,Product,Profile,CartItem,Order,OrderItem,Notification,WishlistItem
admin.site.site_header='Shoport · Store management'
admin.site.site_title='Shoport Admin'
admin.site.index_title='Store operations'
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display=('name','category','price','stock','active')
    list_editable=('price','stock','active')
    list_filter=('category','active')
    search_fields=('name',)
    readonly_fields=('image',)
    def has_add_permission(self,request): return False  # Uploads are not persistent on free hosting.
class Items(admin.TabularInline):
    model=OrderItem
    readonly_fields=('product','name','unit_price','quantity')
    extra=0
    can_delete=False
    def has_add_permission(self,request,obj=None):return False
class OrderAdminForm(forms.ModelForm):
    class Meta:
        model=Order
        fields='__all__'
    def clean_status(self):
        status=self.cleaned_data['status']
        if self.instance.payment_status=='Pending' and status!='Pending Payment':
            raise forms.ValidationError('Pending test payments must be reconciled before changing status.')
        return status

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    form=OrderAdminForm
    list_display=('id','full_name','total','status','payment_status','tracking_number','created_at')
    list_filter=('status','created_at')
    search_fields=('full_name','mobile','user__username')
    readonly_fields=('user','full_name','mobile','address','city','state','postal_code','total','payment_method','payment_status','razorpay_order_id','razorpay_payment_id','created_at','updated_at')
    inlines=[Items]
    def has_add_permission(self,request):return False
    def has_delete_permission(self,request,obj=None):return False
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display=('message','created_at','read')
    list_editable=('read',)
    list_filter=('read',)
    readonly_fields=('order','message','created_at')
admin.site.register(Profile)
admin.site.register(CartItem)

admin.site.register(Category)
admin.site.register(WishlistItem)
