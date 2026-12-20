from django.contrib import admin
from .models import (
    OrganizerRequest,
    OrganizerRequestStatus,
    UserProfile,
)
from .services import approve_organizer_request, reject_organizer_request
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

        pending_requests = queryset.filter(
            status=OrganizerRequestStatus.PENDING
        )

        for organizer_request in pending_requests:
            approve_organizer_request(organizer_request)
        self.message_user(request,f"{pending_requests.count()} pending request(s) approved.")
            

    @admin.action(description='Reject selected requests')
    def reject_requests(self, request, queryset):

        pending_requests = queryset.filter(
            status=OrganizerRequestStatus.PENDING
        )
        count = 0

        for organizer_request in pending_requests:
            if reject_organizer_request(organizer_request):
                count += 1
        self.message_user(request,f"{count} pending request(s) rejected.")


    
