from django.contrib import admin

from .models import (
    InterviewResult,
    MockInterviewResult
)

admin.site.register(InterviewResult)
admin.site.register(MockInterviewResult)
