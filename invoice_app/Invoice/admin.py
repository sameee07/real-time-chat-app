# from django.contrib import admin
# from .models import Invoice
# # Register your models here.
# admin.site.register(Invoice)

from django.contrib import admin
from .models import Invoice

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'product', 'quantity', 'total_price', 'user')
    readonly_fields = ('total_price',)
