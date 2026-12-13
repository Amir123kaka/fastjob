from django.urls import path
from . import views

app_name = 'chat_app'

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('room/<int:room_id>/', views.chat_room, name='chat_room'),
    path('room/<int:room_id>/send/', views.send_message, name='send_message'),
    path('room/<int:room_id>/fetch/', views.fetch_messages, name='fetch_messages'),
    path('unread/', views.unread_total, name='unread_total'),
    path('start/<str:username>/', views.start_chat, name='start_chat'),
]
