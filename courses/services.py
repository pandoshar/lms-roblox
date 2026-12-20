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
