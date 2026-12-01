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

        # Una consulta de lectura y escrituras solo ante cambios reales.
        # Evita 17 UPDATE innecesarios en cada arranque del servicio.
        existentes = {
            (tarea.modulo, tarea.nombre): tarea
            for tarea in Task.objects.all()
        }
        nuevas = []
        modificadas = []

        for modulo, nombre, orden in tareas:
            actual = existentes.get((modulo, nombre))
            if actual is None:
                nuevas.append(Task(modulo=modulo, nombre=nombre,
                                   orden=orden, activo=True))
            elif actual.orden != orden or not actual.activo:
                actual.orden = orden
                actual.activo = True
                modificadas.append(actual)

        if nuevas:
            Task.objects.bulk_create(nuevas)
        if modificadas:
            Task.objects.bulk_update(modificadas, ['orden', 'activo'])

        self.stdout.write(
            self.style.SUCCESS(
                f'Tareas cargadas. Creadas: {len(nuevas)} | '
                f'Actualizadas: {len(modificadas)}'
            )
        )
