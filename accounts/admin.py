from django.contrib import admin
from .models import UserProfile,OrganizerRequest
from django.utils import timezone
from django.db import transaction
from django.contrib import messages
# Register your models here.

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user','role','phone','created_at')
    list_filter = ('role',)
    search_fields = ('user__username','user__email')

@admin.register(OrganizerRequest)
class OrganizerRequestAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'status',
        'requested_at',
        'reviewed_at'
    )
    list_filter = ('status', 'requested_at')
    search_fields = ('user__username', 'reason')
    readonly_fields = ('requested_at', 'reviewed_at')
    actions = ['approve_requests', 'reject_requests']

    @admin.action(description='Approve selected requests')
    def approve_requests(self, request, queryset):

        pending_requests = queryset.filter(status='pending')

        with transaction.atomic():

            for organizer_request in pending_requests:

                profile, created = UserProfile.objects.get_or_create(
                    user = organizer_request.user
                )
                profile.role = 'organizer'
                profile.save()
                
                organizer_request.status = 'approved'
                organizer_request.reviewed_at = timezone.now()
                organizer_request.save()
        self.message_user(request,f"{pending_requests.count()} pending request(s) approved.")
            

    @admin.action(description='Reject selected requests')
    def reject_requests(self, request, queryset):

        pending_requests = queryset.filter(status='pending')
        count = pending_requests.count()

        pending_requests.update(
            status='rejected',
            reviewed_at=timezone.now()
        )
        self.message_user(request,f"{count} pending request(s) rejected.")


    
