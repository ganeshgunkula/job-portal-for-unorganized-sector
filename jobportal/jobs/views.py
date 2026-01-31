from django.shortcuts import render, redirect, get_object_or_404
from .models import Job, JobApplication, Message, Like
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from accounts.models import Profile
from django.utils import timezone
from datetime import timedelta

def get_unseen_count(user):
    """Get count of unseen messages for a user"""
    return Message.objects.filter(recipient=user, is_read=False).count()

@login_required
def post_job(request):
    # Check if user is employer
    profile = Profile.objects.get(user=request.user)
    if profile.role != 'employer':
        return HttpResponseForbidden("Only employers can post jobs.")
    
    if request.method == "POST":
        image = request.FILES.get('image', None)
        Job.objects.create(
            employer=request.user,
            title=request.POST['title'],
            description=request.POST['description'],
            location=request.POST['location'],
            wage=request.POST['wage'],
            image=image,
            category=request.POST.get('category', 'other')
        )
        return redirect('job_list')

    unseen_count = get_unseen_count(request.user)
    return render(request, 'post_job.html', {'unseen_count': unseen_count})


@login_required
def job_list(request):
    location = request.GET.get('location')
    category = request.GET.get('category')

    jobs = Job.objects.all()
    if location:
        jobs = jobs.filter(location__icontains=location)
    if category:
        jobs = jobs.filter(category=category)
    
    profile = Profile.objects.get(user=request.user)
    user_applications = {}
    user_likes = set()
    
    if profile.role == 'worker':
        user_applications = JobApplication.objects.filter(worker=request.user).values_list('job_id', flat=True)
        user_likes = set(Like.objects.filter(user=request.user).values_list('job_id', flat=True))

    # provide categories for filter UI
    categories = Job.CATEGORY_CHOICES
    unseen_count = get_unseen_count(request.user)

    return render(request, 'job_list.html', {
        'jobs': jobs,
        'user_profile': profile,
        'user_applications': user_applications,
        'user_likes': user_likes,
        'categories': categories,
        'unseen_count': unseen_count,
    })


@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    profile = Profile.objects.get(user=request.user)
    
    # Only workers can apply
    if profile.role != 'worker':
        return HttpResponseForbidden("Only workers can apply for jobs.")
    
    # Check if already applied
    application, created = JobApplication.objects.get_or_create(
        job=job,
        worker=request.user,
        defaults={'status': 'applied'}
    )
    
    # If AJAX request return JSON otherwise redirect
    is_ajax = request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
    if is_ajax:
        return JsonResponse({
            'application_id': application.id,
            'created': created,
            'conversation_url': f"{request.scheme}://{request.get_host()}{'/conversation/'+str(application.id)+'/'}"
        })
    else:
        return redirect('conversation', application_id=application.id)


@login_required
def conversation(request, application_id):
    application = get_object_or_404(JobApplication, id=application_id)
    
    # Check if user is either the worker or employer
    if request.user != application.worker and request.user != application.job.employer:
        return HttpResponseForbidden("You don't have access to this conversation.")
    
    if request.method == "POST":
        message_content = request.POST.get('message', '').strip()
        if message_content:
            recipient = application.job.employer if request.user == application.worker else application.worker
            Message.objects.create(
                application=application,
                sender=request.user,
                recipient=recipient,
                content=message_content
            )
        return redirect('conversation', application_id=application.id)
    
    messages = Message.objects.filter(application=application)
    other_user = application.job.employer if request.user == application.worker else application.worker
    
    # Mark messages from other user as read
    Message.objects.filter(application=application, recipient=request.user, is_read=False).update(is_read=True)
    unseen_count = get_unseen_count(request.user)

    return render(request, 'conversation.html', {
        'application': application,
        'messages': messages,
        'other_user': other_user,
        'unseen_count': unseen_count,
    })


@login_required
def my_conversations(request):
    profile = Profile.objects.get(user=request.user)
    
    if profile.role == 'worker':
        applications = JobApplication.objects.filter(worker=request.user).select_related('job', 'job__employer')
    else:  # employer
        applications = JobApplication.objects.filter(job__employer=request.user).select_related('job', 'worker')
    
    unseen_count = get_unseen_count(request.user)
    
    return render(request, 'conversations.html', {
        'applications': applications,
        'user_profile': profile,
        'unseen_count': unseen_count,
    })


@login_required
def delete_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    profile = Profile.objects.get(user=request.user)

    # Only the employer who posted the job can delete it
    if profile.role != 'employer' or job.employer != request.user:
        return HttpResponseForbidden("You don't have permission to delete this job.")

    if request.method == 'POST':
        job.delete()
        return redirect('job_list')

    return HttpResponseForbidden('Invalid request')


@login_required
def like_job(request, job_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    job = get_object_or_404(Job, id=job_id)
    
    like_obj, created = Like.objects.get_or_create(job=job, user=request.user)
    
    if not created:
        # Unlike
        like_obj.delete()
        liked = False
    else:
        # Like
        liked = True
    
    like_count = job.likes.count()
    
    return JsonResponse({
        'liked': liked,
        'like_count': like_count
    })


@login_required
def check_messages(request):
    """AJAX endpoint to check for new unseen messages"""
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    unseen_count = get_unseen_count(request.user)
    
    # Only consider recent unseen messages to avoid repeatedly showing old ones
    time_threshold = timezone.now() - timedelta(minutes=5)
    latest_unseen = Message.objects.filter(
        recipient=request.user,
        is_read=False,
        created_at__gte=time_threshold
    ).select_related('sender', 'application').order_by('-created_at').first()
    
    new_message = None
    if latest_unseen:
        new_message = {
            'id': latest_unseen.id,
            'sender': latest_unseen.sender.username,
            'preview': latest_unseen.content[:100],  # First 100 chars
            'application_id': latest_unseen.application.id,
            'created_at': latest_unseen.created_at.isoformat()
        }
    
    return JsonResponse({
        'unseen_count': unseen_count,
        'new_message': new_message
    })
