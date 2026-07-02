from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # API Endpoints
    path('api/info/', views.app_info, name='app_info'),
    path('api/home/', views.home_api, name='home_api'),
    path('api/user-profile/', views.user_profile, name='user_profile'),
    path('api/register/', views.register_user, name='register'),
    path('api/login/', views.login_user, name='login'),
    # Web Views
    path('register/', views.register_page, name='register_page'),
    path('login/', views.login_page, name='login_page'),
    path('logout/', views.logout_user, name='logout'),
    path('', views.HomeView.as_view(), name='home'),
]
