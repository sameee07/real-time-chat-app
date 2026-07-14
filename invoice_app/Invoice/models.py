
# from django.db import models
# from Product.models import Product
# from Clients.models import Clien_Details
# from user.models import Users
# from django.contrib.auth.models import User
# class Invoice(models.Model):
#     client = models.ForeignKey(
#         Clien_Details,
#         on_delete=models.CASCADE
#     )

#     product = models.ForeignKey(
#         Product,
#         on_delete=models.CASCADE
#     )

#     user = models.ForeignKey(
#         Users,
#         on_delete=models.SET_NULL,
#         null=True
#     )
#     user = models.ForeignKey( User, on_delete=models.SET_NULL, null=True )
#     quantity = models.PositiveIntegerField()
    
#     created_at = models.DateTimeField(auto_now_add=True)

#     def total_price(self):
#         return self.quantity * self.product.price

#     def __str__(self):
#         return f"Invoice #{self.id}"


from django.db import models
from django.conf import settings
from Product.models import Product
from Clients.models import Clien_Details
from user.models import Users
class Invoice(models.Model):
    client = models.ForeignKey(Clien_Details, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    user = models.ForeignKey(
        Users,
        on_delete=models.CASCADE,
        null=True,
    )

    quantity = models.PositiveIntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.product.price
        super().save(*args, **kwargs)


    def __str__(self):
        return f"Invoice #{self.id}"
# Digival@123