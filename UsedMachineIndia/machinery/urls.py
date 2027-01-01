from django.urls import path

from . import views

urlpatterns = [
    path('', views.machinery_list, name='machinery_list'),
    path('categories/', views.category_list, name='machinery_categories'),
    path('category/<slug:slug>/', views.category_machinery_list, name='machinery_by_category'),
    path('<slug:slug>/', views.machinery_detail, name='machinery_detail'),
]
