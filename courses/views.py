from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.db.models import Count, Max
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Course, Lesson, LessonProgress, Quiz, QuizAttempt
from .services import grade_quiz, is_module_open


@login_required
def course_list(request):
    courses = Course.objects.all()
    return render(request, 'courses/course_list.html', {'courses': courses})


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            group, _ = Group.objects.get_or_create(name='Student')
            user.groups.add(group)
            login(request, user)
            return redirect('course_list')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})


def module_locked(request, module):
    return render(request, 'courses/module_locked.html', {'module': module}, status=403)


@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    modules = list(course.modules.select_related('quiz').prefetch_related('lessons'))

    completed_ids = set(
        LessonProgress.objects
        .filter(user=request.user, lesson__module__course=course)
        .values_list('lesson_id', flat=True)
    )
    best_scores = dict(
        QuizAttempt.objects
        .filter(user=request.user, quiz__module__course=course)
        .values('quiz_id')
        .annotate(best=Max('score'))
        .values_list('quiz_id', 'best')
    )
    for module in modules:
        quiz = getattr(module, 'quiz', None)
        module.best_score = best_scores.get(quiz.id) if quiz else None
        module.is_open = is_module_open(request.user, module)

    return render(request, 'courses/course_detail.html', {
        'course': course,
        'modules': modules,
        'completed_ids': completed_ids,
    })


@login_required
def lesson_detail(request, lesson_id):
    lesson = get_object_or_404(Lesson.objects.select_related('module__course'), id=lesson_id)
    if not is_module_open(request.user, lesson.module):
        return module_locked(request, lesson.module)
    is_completed = LessonProgress.objects.filter(user=request.user, lesson=lesson).exists()
    return render(request, 'courses/lesson_detail.html', {
        'lesson': lesson,
        'is_completed': is_completed,
    })


@login_required
@require_POST
def toggle_lesson_complete(request, lesson_id):
    lesson = get_object_or_404(Lesson.objects.select_related('module__course'), id=lesson_id)
    if not is_module_open(request.user, lesson.module):
        return module_locked(request, lesson.module)
    progress, created = LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)
    if not created:
        progress.delete()
    return redirect('lesson_detail', lesson_id=lesson.id)


@login_required
def quiz_detail(request, quiz_id):
    quiz = get_object_or_404(Quiz.objects.select_related('module__course'), id=quiz_id)
    if not is_module_open(request.user, quiz.module):
        return module_locked(request, quiz.module)
    questions = quiz.questions.prefetch_related('choices')

    if request.method == 'POST':
        answers = {}
        for question in questions:
            value = request.POST.get(f'question_{question.id}')
            if value and value.isdigit():
                answers[question.id] = int(value)

        score = grade_quiz(quiz, answers)
        attempt = QuizAttempt.objects.create(
            user=request.user,
            quiz=quiz,
            score=score,
            passed=score >= quiz.pass_score,
        )
        return redirect('quiz_result', attempt_id=attempt.id)

    return render(request, 'courses/quiz_detail.html', {
        'quiz': quiz,
        'questions': questions,
    })


@login_required
def quiz_result(request, attempt_id):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related('quiz__module__course'),
        id=attempt_id,
        user=request.user,
    )
    return render(request, 'courses/quiz_result.html', {'attempt': attempt})


@login_required
def my_progress(request):
    courses = Course.objects.annotate(total_lessons=Count('modules__lessons'))

    done_by_course = dict(
        LessonProgress.objects
        .filter(user=request.user)
        .values('lesson__module__course_id')
        .annotate(done=Count('id'))
        .values_list('lesson__module__course_id', 'done')
    )

    rows = []
    for course in courses:
        done = done_by_course.get(course.id, 0)
        total = course.total_lessons
        percent = round(done * 100 / total) if total else 0
        rows.append({'course': course, 'done': done, 'total': total, 'percent': percent})

    attempts = (
        QuizAttempt.objects
        .filter(user=request.user)
        .select_related('quiz__module__course')[:10]
    )

    return render(request, 'courses/my_progress.html', {
        'rows': rows,
        'attempts': attempts,
    })
