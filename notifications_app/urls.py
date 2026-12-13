from django.urls import path
from . import views

app_name = 'notifications_app'

urlpatterns = [
    path('', views.notifications_list, name='notifications_list'),
    path('<int:notif_id>/open/', views.notification_open, name='notification_open'),
    path('<int:notif_id>/read/', views.mark_as_read, name='mark_as_read'),
    path('mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('unread-count/', views.unread_count, name='unread_count'),
]
