from django.contrib import admin
from .models import Category, Event, Registration
# Register your models here.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'date', 'venue', 'organizer', 'capacity')
    list_filter = ('category', 'date')
    search_fields = ('title', 'venue')

# admin.site.register(Event)
admin.site.register(Registration)