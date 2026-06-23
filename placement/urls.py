from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path(
        'progress-report/',
        views.progress_report,
        name='progress_report'
    ),

    path(
        'ask-doubt/',
        views.ask_doubt,
        name='ask_doubt'
    ),

    path(
        'history/',
        views.interview_history,
        name='history'
    ),

    path(
    "feedback/<int:result_id>/",
    views.view_feedback,
    name="view_feedback"
    ),

    path(
    'mock-interview/',
    views.mock_interview,
    name='mock_interview'
   ),
]