from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('jobs', views.JobViewSet)
router.register('applications', views.JobApplicationViewSet)
router.register('attendance', views.AttendanceViewSet)
router.register('payments', views.PaymentViewSet)
router.register('ratings', views.RatingViewSet)
router.register('chat', views.ChatMessageViewSet)
router.register('notifications', views.NotificationViewSet)

urlpatterns = [
    path('auth/register/', views.register),
    path('auth/login/', views.login),
    path('auth/profile/', views.profile),
    path('auth/profile/update/', views.update_profile),
    path('labour/search/', views.search_labour),
    path('', include(router.urls)),
]