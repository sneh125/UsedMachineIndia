from django.urls import path

from . import views

urlpatterns = [
    path('dashboard/', views.seller_dashboard, name='seller_dashboard'),
    path('profile/', views.seller_profile, name='seller_profile'),
    path('machinery/', views.seller_machinery, name='seller_machinery'),
    path('machinery/add/', views.seller_add_machinery, name='seller_add_machinery'),
    path('machinery/<slug:slug>/edit/', views.seller_edit_machinery, name='seller_edit_machinery'),
    path('machinery/<slug:slug>/delete/', views.seller_delete_machinery, name='seller_delete_machinery'),
    path('enquiries/', views.seller_enquiries, name='seller_enquiries'),
]
