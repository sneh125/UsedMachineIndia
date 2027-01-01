from django.urls import path

from . import views

urlpatterns = [
    path('send/<slug:slug>/', views.send_enquiry, name='send_enquiry'),
    path('buyer/', views.buyer_enquiry_list, name='buyer_enquiry_list'),
    path('buyer/<int:pk>/', views.buyer_enquiry_detail, name='buyer_enquiry_detail'),
    path('seller/', views.seller_enquiry_list, name='seller_enquiry_list'),
    path('seller/<int:pk>/', views.seller_enquiry_detail, name='seller_enquiry_detail'),
]
