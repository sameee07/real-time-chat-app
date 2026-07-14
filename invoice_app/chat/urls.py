from django.urls import path , include
from . import views 

urlpatterns = [
    path('', views.user_list, name='chat_users'),
    path('<int:user_id>/', views.chat_detail, name='chat_detail'),
    path('create-group/', views.create_group, name='create_group'),
    path("groups/<int:group_id>/", views.group_chat_detail, name="group_chat_detail"),
    path('message/<int:message_id>/delivery-details/', views.get_message_delivery_details, name='message_delivery_details'),
    

]
