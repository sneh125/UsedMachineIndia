from django.urls import path

from . import views

urlpatterns = [
    path('dashboard/', views.management_dashboard, name='management_dashboard'),
    path('buyers/', views.management_buyers, name='management_buyers'),
    path('buyers/<int:pk>/', views.management_buyer_detail, name='management_buyer_detail'),
    path('buyers/<int:pk>/toggle-status/', views.management_buyer_toggle_status, name='management_buyer_toggle_status'),
    path('sellers/', views.management_sellers, name='management_sellers'),
    path('sellers/<int:pk>/', views.management_seller_detail, name='management_seller_detail'),
    path('sellers/<int:pk>/toggle-status/', views.management_seller_toggle_status, name='management_seller_toggle_status'),
    path('machinery/', views.management_machinery_list, name='management_machinery_list'),
    path('machinery/<int:pk>/', views.management_machinery_detail, name='management_machinery_detail'),
    path('machinery/<int:pk>/approve/', views.management_machinery_approve, name='management_machinery_approve'),
    path('machinery/<int:pk>/reject/', views.management_machinery_reject, name='management_machinery_reject'),
    path('machinery/<int:pk>/mark-sold/', views.management_machinery_mark_sold, name='management_machinery_mark_sold'),
    path('machinery/<int:pk>/edit/', views.management_machinery_edit, name='management_machinery_edit'),
    path('machinery/<int:pk>/delete/', views.management_machinery_delete, name='management_machinery_delete'),
    path('categories/', views.management_categories, name='management_categories'),
    path('categories/add/', views.management_category_add, name='management_category_add'),
    path('categories/<int:pk>/edit/', views.management_category_edit, name='management_category_edit'),
    path('categories/<int:pk>/toggle/', views.management_category_toggle, name='management_category_toggle'),
    path('categories/<int:pk>/delete/', views.management_category_delete, name='management_category_delete'),
    path('enquiries/', views.management_enquiries, name='management_enquiries'),
    path('enquiries/<int:pk>/', views.management_enquiry_detail, name='management_enquiry_detail'),
]
