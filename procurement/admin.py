from django.contrib import admin
from .models import PurchaseOrder, PurchaseOrderItem, SparePartRequest

admin.site.register(PurchaseOrder)
admin.site.register(PurchaseOrderItem)
admin.site.register(SparePartRequest)
