from django.urls import path
from . import views

urlpatterns = [
    path('contact/', views.contact_view, name='contact_page'),
    path('contacts/',views.contact_list,name='contact_list'),
    path('contacts/<int:id>/',views.contact_detail,name='contact_detail'),
    path('contacts/edit/<int:id>/',views.contact_update,name='contact_update'),
    path('contacts/delete/<int:id>/',views.contact_delete,name='contact_delete'),
    path('excel-preview/', views.excel_preview, name='excel_preview'),
]
