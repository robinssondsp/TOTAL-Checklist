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
        self.assertContains(response, 'class="header-logo-24g"')
        self.assertContains(response, 'alt="Logo 24g"')
        self.assertContains(response, "barra.querySelector('.day-chip.active')")
        self.assertContains(response, 'barra.scrollLeft += desplazamiento;')
        self.assertContains(response, "fetch(url, {")
        self.assertContains(response, "window.history.pushState(")
        self.assertContains(response, "new FormData(form)")
        self.assertContains(response, "window.addEventListener('popstate'")


    def test_ajax_navigation_returns_only_checklist_fragment(self):
        response = self.client.get(
            reverse('checklist:inicio'),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<main class="app">')
        self.assertContains(response, 'class="task-row"', count=17)
        self.assertNotContains(response, '<!DOCTYPE html>')
        self.assertNotContains(response, '<script>')
        self.assertNotContains(response, '<link rel="stylesheet"')
        self.assertNotContains(response, 'window.addEventListener')
        full_page = self.client.get(reverse('checklist:inicio'))
        self.assertContains(full_page, '<!DOCTYPE html>')
        self.assertContains(full_page, "headers: {'X-Requested-With': 'XMLHttpRequest'}")

    def test_mobile_response_supports_gzip_compression(self):
        import gzip

        response = self.client.get(
            reverse('checklist:inicio'),
            HTTP_ACCEPT_ENCODING='gzip',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Encoding'], 'gzip')
        self.assertIn('Accept-Encoding', response.get('Vary', ''))
        html = gzip.decompress(response.content).decode('utf-8')
        self.assertIn('TOTAL Checklist', html)
        self.assertIn('class="task-row"', html)
        self.assertIn('class="kpi kpi-', html)

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 12, 2))
    def test_calendar_marks_only_days_with_confirmed_progress(self, mocked_today):
        TaskCheck.objects.create(
            tarea=self.task, fecha=date(2026, 12, 1),
            completada=True, actualizado_por=self.user,
        )
        response = self.client.get(reverse('checklist:inicio'))
        days = {item['fecha']: item for item in response.context['dias_calendario']}
        self.assertEqual(days[date(2026, 12, 1)]['realizadas'], 1)
        self.assertFalse(days[date(2026, 12, 1)]['completo'])
        self.assertEqual(days[date(2026, 12, 2)]['realizadas'], 0)
        self.assertContains(response, 'data-day-progress="1"')
        self.assertContains(response, 'class="day-progress-dot has-progress"')
        self.assertContains(response, 'class="daily-hero"')
        self.assertContains(response, 'data-daily-count')
        self.assertContains(response, 'data-daily-pct')

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 12, 2))
    def test_completed_module_badge_uses_saved_tasks(self, mocked_today):
        for task in Task.objects.filter(modulo='SISTEMAS'):
            TaskCheck.objects.create(
                tarea=task, fecha=date(2026, 12, 2),
                completada=True, actualizado_por=self.user,
            )
        response = self.client.get(reverse('checklist:inicio'))
        self.assertContains(response, 'class="module-complete"', count=1)
        self.assertContains(response, 'aria-label="Módulo completado"')
        self.assertContains(response, 'class="module-complete is-hidden"', count=2)
        self.assertContains(response, 'data-daily-count>4 / 17 tareas')

    def test_satin_theme_is_lightweight_and_keeps_mobile_navigation(self):
        from pathlib import Path
        from django.conf import settings
        response = self.client.get(reverse('checklist:inicio'))
        self.assertContains(response, '?v=satinado-4')
        self.assertContains(response, 'class="day-progress-dot', count=len(response.context['dias_mes']))
        self.assertContains(response, "updateModuleProgress(form, completedBefore, completedNow)")
        self.assertContains(response, "updateSummary(nextCount")
        css = (Path(settings.BASE_DIR) / 'static/css/styles.css').read_text(encoding='utf-8')
        self.assertIn('TOTAL Checklist V.1 | Turquesa satinado', css)
        self.assertIn('radial-gradient(ellipse at 78% 15%', css)
        self.assertIn('.daily-hero-fill', css)
        self.assertIn('prefers-reduced-motion: reduce', css)

    def test_icons_exist_for_every_module_and_task(self):
        response = self.client.get(reverse('checklist:inicio'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [module['icono'] for module in response.context['modulos']],
            ['sistemas', 'tienda', 'deposito'],
        )
        self.assertTrue(all(
            task['icono']
            for module in response.context['modulos']
            for task in module['tareas']
        ))
        self.assertContains(response, 'class="module-icon"', count=3)
        self.assertContains(response, 'class="task-icon"', count=17)
        self.assertContains(response, 'id="icon-whatsapp"')
        self.assertContains(response, 'id="icon-cajas"')

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 11, 30))
    def test_infographic_kpis_show_correct_counts_and_percentages(self, mocked_today):
        tareas = Task.objects.filter(activo=True).order_by('id')[:8]
        for tarea in tareas:
            TaskCheck.objects.create(
                tarea=tarea,
                fecha=date(2026, 11, 30),
                completada=True,
                actualizado_por=self.user,
            )

        response = self.client.get(reverse('checklist:inicio'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_tareas'], 17)
        self.assertEqual(response.context['realizadas'], 8)
        self.assertEqual(response.context['pendientes'], 9)
        self.assertEqual(response.context['porcentaje'], 47.1)
        self.assertContains(response, 'class="kpi kpi-', count=4)
        self.assertContains(response, 'data-ring="done"')
        self.assertContains(response, 'data-ring="advance"')
        self.assertContains(response, 'data-kpi="pending-bar"')
        self.assertContains(response, 'style="--progress:47%;"', count=2)
        self.assertContains(response, 'style="width:53%;"')
        self.assertContains(response, "ring.style.setProperty('--progress', completedPct + '%');")

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 11, 30))
    def test_module_progress_matches_saved_tasks(self, mocked_today):
        from .models import TaskCheck

        tasks = list(Task.objects.filter(modulo='SISTEMAS').order_by('orden')[:2])
        for task in tasks:
            TaskCheck.objects.create(
                tarea=task,
                fecha=date(2026, 11, 30),
                completada=True,
                actualizado_por=self.user,
            )
        response = self.client.get(reverse('checklist:inicio'))
        modules = response.context['modulos']
        self.assertEqual((modules[0]['realizadas'], modules[0]['total']), (2, 4))
        self.assertEqual(modules[0]['porcentaje'], 50.0)
        self.assertEqual((modules[1]['realizadas'], modules[1]['total']), (0, 8))
        self.assertContains(response, 'class="module-count"', count=3)
        self.assertContains(response, 'class="module-progress"', count=3)
        self.assertContains(response, 'aria-valuenow="2"')
        self.assertContains(response, 'width:50.000000%;')

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 11, 30))
    def test_completed_day_message_depends_on_saved_progress(self, mocked_today):
        for task in Task.objects.filter(activo=True):
            TaskCheck.objects.create(
                tarea=task,
                fecha=date(2026, 11, 30),
                completada=True,
                actualizado_por=self.user,
            )
        response = self.client.get(reverse('checklist:inicio'))
        self.assertContains(response, 'class="day-complete"')
        self.assertContains(response, '¡Jornada completada!')
        self.assertContains(response, 'updateCompletionBanner(result.realizadas')
        self.assertContains(response, "updateModuleProgress(form, completedBefore, completedNow)")

    def test_background_particles_are_decorative_and_paused_when_hidden(self):
        from pathlib import Path
        from django.conf import settings

        response = self.client.get(reverse('checklist:inicio'))
        self.assertContains(response, "document.addEventListener('visibilitychange'")
        self.assertContains(response, "'background-paused'")
        css = (Path(settings.BASE_DIR) / 'static/css/styles.css').read_text(
            encoding='utf-8'
        )
        self.assertIn('body::before,', css)
        self.assertIn('body.background-paused::before', css)
        self.assertIn('pointer-events: none;', css)
        self.assertIn('prefers-reduced-motion: reduce', css)

    def test_industrial_theme_keeps_navigation_and_task_controls(self):
        from pathlib import Path
        from django.conf import settings

        response = self.client.get(reverse('checklist:inicio'))
        self.assertContains(response, 'content="#0b6f73"')
        self.assertContains(response, '?v=corporativo-3')
        self.assertContains(response, 'class="task-row"', count=17)
        self.assertContains(response, 'class="kpi kpi-', count=4)
        self.assertContains(response, 'class="module-title"', count=3)
        css = (Path(settings.BASE_DIR) / 'static/css/styles.css').read_text(
            encoding='utf-8'
        )
        self.assertIn('TOTAL V.1 | Industrial Pulse', css)
        self.assertIn('background: linear-gradient(180deg, #0b6f73 0%, #dfe5e7 100%)', css)
        self.assertIn('TOTAL V.1 | Tema corporativo claro', css)
        self.assertIn('linear-gradient(145deg, #ffffff, #e9f4f3)', css)
        self.assertIn('linear-gradient(145deg, #ffffff, #f1f7f7)', css)
        self.assertIn('background: linear-gradient(160deg, #ffffff, #edf5f5)', css)

        self.assertIn('date-toolbar-label', css)
        self.assertIn('.task-btn.done', css)
        self.assertIn('body.background-paused::before', css)
        self.assertIn('prefers-reduced-motion: reduce', css)

    def test_seed_tasks_is_idempotent_and_keeps_existing_checks(self):
        selected = self.task
        selected_id = selected.pk
        TaskCheck.objects.create(
            tarea=selected,
            fecha=date(2026, 11, 28),
            completada=True,
            actualizado_por=self.user,
        )
        output = StringIO()
        call_command('seed_tasks', stdout=output)
        self.assertEqual(Task.objects.filter(activo=True).count(), 17)
        self.assertEqual(Task.objects.get(pk=selected_id).nombre, 'Estado de WhatsApp')
        self.assertTrue(TaskCheck.objects.get(tarea_id=selected_id).completada)
        self.assertIn('Creadas: 0 | Actualizadas: 0', output.getvalue())

    @patch('checklist.views.timezone.localdate', return_value=date(2026, 11, 30))
    def test_kpis_ignore_inactive_task_checks(self, mocked_today):
        inactive = Task.objects.create(modulo='SISTEMAS', nombre='Prueba inactiva',
                                       orden=99, activo=False)
        TaskCheck.objects.create(
            tarea=inactive, fecha=date(2026, 11, 30),
            completada=True, actualizado_por=self.user
        )
        response = self.client.get(reverse('checklist:inicio'))
        self.assertEqual(response.context['total_tareas'], 17)
        self.assertEqual(response.context['realizadas'], 0)
        self.assertEqual(response.context['pendientes'], 17)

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

    def test_ajax_task_toggle_returns_confirmed_state_and_kpis(self):
        url = f'{reverse("checklist:inicio")}?fecha=2026-11-28'
        headers = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}

        checked = self.client.post(url, {'tarea_id': self.task.id}, **headers)
        self.assertEqual(checked.status_code, 200)
        self.assertEqual(checked['Content-Type'], 'application/json')
        self.assertEqual(checked.json(), {
            'tarea_id': self.task.id,
            'completada': True,
            'total_tareas': 17,
            'realizadas': 1,
            'pendientes': 16,
            'porcentaje': 5.9,
        })

        unchecked = self.client.post(url, {'tarea_id': self.task.id}, **headers)
        self.assertEqual(unchecked.status_code, 200)
        self.assertFalse(unchecked.json()['completada'])
        self.assertEqual(unchecked.json()['realizadas'], 0)
        self.assertEqual(unchecked.json()['pendientes'], 17)

    def test_ajax_requires_login(self):
        self.client.logout()
        url = f'{reverse("checklist:inicio")}?fecha=2026-11-28'
        response = self.client.post(
            url,
            {'tarea_id': self.task.id},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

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


    def test_login_has_processing_indicator_without_changing_post_action(self):
        self.client.logout()
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="login-form"')
        self.assertContains(response, 'class="login-spinner"')
        self.assertContains(response, 'Ingresando…')
        self.assertContains(response, "form.addEventListener('submit'")
        self.assertContains(response, "window.addEventListener('pageshow', resetLogin)")
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')

    def test_login_rejects_invalid_password_and_keeps_form_available(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {
            'username': 'encargado',
            'password': 'incorrecta',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="login-submit"')
        self.assertContains(response, 'class="login-spinner"')
        self.assertFalse(response.wsgi_request.user.is_authenticated)



class BusinessDayTests(TestCase):
    def test_month_days_include_monday_through_saturday_but_not_sunday(self):
        days = dias_habiles_del_mes(2026, 11)

        self.assertTrue(days)
        self.assertTrue(all(day.weekday() < 6 for day in days))
        self.assertIn(date(2026, 11, 28), days)
        self.assertNotIn(date(2026, 11, 29), days)
