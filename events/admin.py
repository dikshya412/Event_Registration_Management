from django.contrib import admin
from django_ckeditor_5.fields import CKEditor5Field
from django_ckeditor_5.widgets import CKEditor5Widget

from .models import Category, Event, Registration
# Register your models here.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    formfield_overrides = {
        CKEditor5Field: {
            'widget': CKEditor5Widget(config_name='default'),
        },
    }
    list_display = (
        'title',
        'category',
        'date',
        'venue',
        'organizer',
        'capacity',
        'approval_status',
    )
    list_filter = ('approval_status', 'category', 'date')
    search_fields = ('title', 'venue')

# admin.site.register(Event)
admin.site.register(Registration)