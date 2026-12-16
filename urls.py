from django.urls import path
from backend.checker import views
urlpatterns = [path('health/',views.health,name='health'),path('',views.home,name='home'),path('api/check/',views.check,name='check'),path('api/demo/',views.demo,name='demo'),path('example/<str:kind>/',views.example,name='example')]
