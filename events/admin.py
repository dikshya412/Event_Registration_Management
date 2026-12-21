from django.contrib import admin
from .models import Category, Event, Registration
# Register your models here.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'category', 'date', 'venue', 'organizer', 'capacity',
        'approval_status',
    )
    list_filter = ('approval_status', 'category', 'date')
    search_fields = ('title', 'venue')
    actions = ('approve_events', 'reject_events')

    @admin.action(description='Approve selected events')
    def approve_events(self, request, queryset):
        count = queryset.filter(approval_status='pending').update(
            approval_status='approved'
        )
        self.message_user(request, f'{count} pending event(s) approved.')

    @admin.action(description='Reject selected events')
    def reject_events(self, request, queryset):
        count = queryset.filter(approval_status='pending').update(
            approval_status='rejected'
        )
        self.message_user(request, f'{count} pending event(s) rejected.')

# admin.site.register(Event)
admin.site.register(Registration)