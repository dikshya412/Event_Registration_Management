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

        from .services import approve_organizer_request

        request_ids = list(
            pending_requests.values_list('id', flat=True)
        )
        with transaction.atomic():
            approved_count = sum(
                approve_organizer_request(request_id)
                for request_id in request_ids
            )
        self.message_user(
            request,
            f"{approved_count} pending request(s) approved."
        )
            

    @admin.action(description='Reject selected requests')
    def reject_requests(self, request, queryset):

        pending_requests = queryset.filter(status='pending')
        count = pending_requests.count()

        pending_requests.update(
            status='rejected',
            reviewed_at=timezone.now()
        )
        self.message_user(request,f"{count} pending request(s) rejected.")


    
