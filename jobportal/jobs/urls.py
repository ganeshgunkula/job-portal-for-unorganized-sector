from django.urls import path
from . import views

urlpatterns = [
    path('post/', views.post_job, name='post_job'),
    path('', views.job_list, name='job_list'),
    path('apply/<int:job_id>/', views.apply_job, name='apply_job'),
    path('like/<int:job_id>/', views.like_job, name='like_job'),
    path('delete/<int:job_id>/', views.delete_job, name='delete_job'),
    path('conversation/<int:application_id>/', views.conversation, name='conversation'),
    path('conversations/', views.my_conversations, name='my_conversations'),
    path('check-messages/', views.check_messages, name='check_messages'),
]
