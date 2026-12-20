from .models import CourseModule, QuizAttempt


def grade_quiz(quiz, answers):
    """
    answers — словарь {id вопроса: id выбранного варианта}.
    Возвращает процент правильных ответов (0–100).
    """
    questions = quiz.questions.prefetch_related('choices')
    total = 0
    correct = 0
    for question in questions:
        total += 1
        chosen_id = answers.get(question.id)
        for choice in question.choices.all():
            if choice.id == chosen_id and choice.is_correct:
                correct += 1
                break
    if total == 0:
        return 0
    return round(correct * 100 / total)


def is_module_open(user, module):
    """
    Модуль открыт, если:
    - пользователь — сотрудник (админ/ментор с is_staff), или
    - это первый модуль курса, или
    - у предыдущего модуля нет теста, или
    - пользователь сдал тест предыдущего модуля (passed=True).
    """
    if user.is_staff:
        return True

    previous = (
        CourseModule.objects
        .filter(course_id=module.course_id, order__lt=module.order)
        .select_related('quiz')
        .order_by('-order')
        .first()
    )
    if previous is None:
        return True

    previous_quiz = getattr(previous, 'quiz', None)
    if previous_quiz is None:
        return True

    return QuizAttempt.objects.filter(user=user, quiz=previous_quiz, passed=True).exists()
