"""
URL configuration for rfid_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from .views import *
from django.conf import settings 
from django.conf.urls.static import static

urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('student/', students, name='student'),
    path('unauthorized/', unauthorized, name='unauthorized'),
    path('check-in/', check_in_view, name='check-in'),
    path('check-out/', check_out_view, name='check-out'),
    path('login-view/', login_view, name='login-view'),
    path('admin/', admin.site.urls),    
    path('api/', include('rfid_api.urls')),
]
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)