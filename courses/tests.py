from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Choice, Course, CourseModule, Lesson, Question, Quiz, QuizAttempt
from .services import grade_quiz, is_module_open


class CourseTestData(TestCase):
    """Общие данные для тестов: курс из двух модулей, тест в первом."""

    def setUp(self):
        self.user = User.objects.create_user(username='student', password='pass12345')
        self.course = Course.objects.create(title='Roblox')
        self.module1 = CourseModule.objects.create(course=self.course, title='Основы', order=1)
        self.module2 = CourseModule.objects.create(course=self.course, title='Скрипты', order=2)
        self.lesson2 = Lesson.objects.create(module=self.module2, title='Урок', content='...', order=1)

        self.quiz = Quiz.objects.create(module=self.module1, title='Тест 1', pass_score=70)
        self.question = Question.objects.create(quiz=self.quiz, text='Вопрос', order=1)
        self.right = Choice.objects.create(question=self.question, text='Да', is_correct=True)
        self.wrong = Choice.objects.create(question=self.question, text='Нет', is_correct=False)


class GradeQuizTests(CourseTestData):

    def test_all_correct_gives_100(self):
        self.assertEqual(grade_quiz(self.quiz, {self.question.id: self.right.id}), 100)

    def test_wrong_answer_gives_0(self):
        self.assertEqual(grade_quiz(self.quiz, {self.question.id: self.wrong.id}), 0)

    def test_quiz_without_questions_gives_0(self):
        empty = Quiz.objects.create(module=self.module2, title='Пустой')
        self.assertEqual(grade_quiz(empty, {}), 0)


class ModuleUnlockTests(CourseTestData):

    def test_first_module_is_open(self):
        self.assertTrue(is_module_open(self.user, self.module1))

    def test_second_module_locked_without_attempts(self):
        self.assertFalse(is_module_open(self.user, self.module2))

    def test_second_module_locked_after_failed_attempt(self):
        QuizAttempt.objects.create(user=self.user, quiz=self.quiz, score=50, passed=False)
        self.assertFalse(is_module_open(self.user, self.module2))

    def test_second_module_open_after_passed_attempt(self):
        QuizAttempt.objects.create(user=self.user, quiz=self.quiz, score=100, passed=True)
        self.assertTrue(is_module_open(self.user, self.module2))

    def test_staff_sees_everything(self):
        self.user.is_staff = True
        self.assertTrue(is_module_open(self.user, self.module2))

    def test_locked_lesson_page_returns_403(self):
        self.client.login(username='student', password='pass12345')
        response = self.client.get(reverse('lesson_detail', args=[self.lesson2.id]))
        self.assertEqual(response.status_code, 403)

    def test_passing_quiz_through_site_unlocks_lesson(self):
        self.client.login(username='student', password='pass12345')
        self.client.post(
            reverse('quiz_detail', args=[self.quiz.id]),
            {f'question_{self.question.id}': self.right.id},
        )
        response = self.client.get(reverse('lesson_detail', args=[self.lesson2.id]))
        self.assertEqual(response.status_code, 200)


class MyProgressTests(CourseTestData):

    def test_progress_counts_completed_lessons(self):
        from .models import LessonProgress
        LessonProgress.objects.create(user=self.user, lesson=self.lesson2)
        self.client.login(username='student', password='pass12345')
        response = self.client.get(reverse('my_progress'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Пройдено уроков: 1 из 1 (100%)')
