from django.urls import path

from . import views

urlpatterns = [
    path('', views.course_list, name='course_list'),
    path('register/', views.register, name='register'),
    path('progress/', views.my_progress, name='my_progress'),
    path('courses/<int:course_id>/', views.course_detail, name='course_detail'),
    path('lessons/<int:lesson_id>/', views.lesson_detail, name='lesson_detail'),
    path('lessons/<int:lesson_id>/complete/', views.toggle_lesson_complete, name='toggle_lesson_complete'),
    path('quizzes/<int:quiz_id>/', views.quiz_detail, name='quiz_detail'),
    path('attempts/<int:attempt_id>/', views.quiz_result, name='quiz_result'),
]
