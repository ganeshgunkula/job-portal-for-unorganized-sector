from django.contrib import admin
from .models import Job, JobApplication, Message

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'employer', 'location', 'wage', 'created_at']
    list_filter = ['created_at', 'location']
    search_fields = ['title', 'employer__username', 'description']

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ['job', 'worker', 'status', 'applied_at']
    list_filter = ['status', 'applied_at']
    search_fields = ['job__title', 'worker__username']
    readonly_fields = ['applied_at']

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['sender', 'application', 'created_at']
    list_filter = ['created_at']
    search_fields = ['sender__username', 'content']
    readonly_fields = ['created_at']
