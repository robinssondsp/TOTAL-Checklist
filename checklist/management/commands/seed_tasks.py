from django.core.management.base import BaseCommand
from checklist.models import Task


class Command(BaseCommand):
    help = 'Carga las tareas iniciales del checklist'

    def handle(self, *args, **kwargs):
        tareas = [
            ('SISTEMAS', 'Estado de WhatsApp', 1),
            ('SISTEMAS', 'Ventas de Meli', 2),
            ('SISTEMAS', 'Responder mensaje', 3),
            ('SISTEMAS', 'Revisión de service', 4),

            ('LAYOUT', 'Estanterías', 1),
            ('LAYOUT', 'Piso', 2),
            ('LAYOUT', 'Mostradores', 3),
            ('LAYOUT', 'Paneles', 4),
            ('LAYOUT', 'Luces', 5),
            ('LAYOUT', 'Expedición', 6),
            ('LAYOUT', 'Baños', 7),
            ('LAYOUT', 'Frente', 8),

            ('DEPOSITO', 'Estanterías', 1),
            ('DEPOSITO', 'Piso', 2),
            ('DEPOSITO', 'Pasillos', 3),
            ('DEPOSITO', 'Luces', 4),
            ('DEPOSITO', 'Cajas vacías', 5),
        ]

        creadas = 0
        actualizadas = 0

        for modulo, nombre, orden in tareas:
            obj, created = Task.objects.update_or_create(
                modulo=modulo,
                nombre=nombre,
                defaults={
                    'orden': orden,
                    'activo': True,
                }
            )
            if created:
                creadas += 1
            else:
                actualizadas += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Tareas cargadas. Creadas: {creadas} | Actualizadas: {actualizadas}'
            )
        )