from django.contrib import admin
from .models import Category, ConsumptionRecord, SparePart, StockMovement, Supplier, Warehouse

admin.site.register(Warehouse)
admin.site.register(Category)
admin.site.register(Supplier)
admin.site.register(SparePart)
admin.site.register(StockMovement)
admin.site.register(ConsumptionRecord)
