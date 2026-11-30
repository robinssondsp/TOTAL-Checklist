from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Task, TaskCheck
from .views import dias_habiles_del_mes


class ChecklistViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username='encargado',
            password='test-password',
        )
        call_command('seed_tasks', stdout=StringIO())

    def setUp(self):
        self.client.force_login(self.user)
        self.task = Task.objects.get(modulo='SISTEMAS', orden=1)

    def test_checklist_displays_all_modules_and_17_tasks(self):
        response = self.client.get(reverse('checklist:inicio'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'checklist/day.html')
        self.assertEqual(
            [(module['codigo'], len(module['tareas']))
             for module in response.context['modulos']],
            [('SISTEMAS', 4), ('LAYOUT', 8), ('DEPOSITO', 5)],
        )
        self.assertContains(response, 'css/styles.css')
        self.assertContains(response, 'PASO DE LA ARENA')
        self.assertContains(response, "barra.querySelector('.day-chip.active')")
        self.assertContains(response, 'barra.scrollLeft += desplazamiento;')
        self.assertContains(response, "fetch(url, {")
        self.assertContains(response, "window.history.pushState(")
        self.assertContains(response, "new FormData(form)")
        self.assertContains(response, "window.addEventListener('popstate'")


    def test_checklist_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('checklist:inicio'))

        self.assertRedirects(
            response,
            f'{reverse("login")}?next={reverse("checklist:inicio")}',
        )

    def test_post_toggles_task_check_on_and_off(self):
        selected_day = '2026-11-28'
        url = f'{reverse("checklist:inicio")}?fecha={selected_day}'

        first_response = self.client.post(url, {'tarea_id': self.task.id})
        check = TaskCheck.objects.get(tarea=self.task)
        self.assertTrue(check.completada)
        self.assertEqual(check.actualizado_por, self.user)
        self.assertRedirects(first_response, url)

        second_response = self.client.post(url, {'tarea_id': self.task.id})
        check.refresh_from_db()
        self.assertFalse(check.completada)
        self.assertRedirects(second_response, url)

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 11, 30))
    def test_today_button_returns_to_local_today_from_another_date(self, mocked_today):
        selected_url = f"{reverse('checklist:inicio')}?fecha=2026-11-28"
        response = self.client.get(selected_url)
        self.assertContains(response, 'aria-label="Ir a hoy"')
        self.assertContains(response, f'href="{reverse("checklist:inicio")}"')

        today_response = self.client.get(reverse('checklist:inicio'))
        self.assertEqual(today_response.context['fecha_actual'], date(2026, 11, 30))
        self.assertFalse(TaskCheck.objects.exists())

    def test_sunday_selection_advances_to_monday(self):
        response = self.client.get(
            reverse('checklist:inicio'),
            {'fecha': '2026-11-29'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['fecha_actual'], date(2026, 11, 30))


class BusinessDayTests(TestCase):
    def test_month_days_include_monday_through_saturday_but_not_sunday(self):
        days = dias_habiles_del_mes(2026, 11)

        self.assertTrue(days)
        self.assertTrue(all(day.weekday() < 6 for day in days))
        self.assertIn(date(2026, 11, 28), days)
        self.assertNotIn(date(2026, 11, 29), days)
