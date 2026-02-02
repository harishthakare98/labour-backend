from django.contrib import admin
from .models import *

admin.site.register(User)
admin.site.register(Job)
admin.site.register(JobApplication)
admin.site.register(Attendance)
admin.site.register(Payment)
admin.site.register(Rating)
admin.site.register(ChatMessage)
admin.site.register(Notification)