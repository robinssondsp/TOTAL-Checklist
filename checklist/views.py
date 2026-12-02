from datetime import date, timedelta
from calendar import monthrange

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import JsonResponse
from django.db.models import Count
from django.utils import timezone

from .models import Task, TaskCheck


def siguiente_dia_habil(fecha):
    while fecha.weekday() == 6:  # domingo
        fecha += timedelta(days=1)
    return fecha


def dias_habiles_del_mes(anio, mes):
    ultimo_dia = monthrange(anio, mes)[1]
    dias = []
    for d in range(1, ultimo_dia + 1):
        actual = date(anio, mes, d)
        if actual.weekday() != 6:  # excluir domingos
            dias.append(actual)
    return dias


@login_required
def checklist_dia(request):
    hoy = timezone.localdate()

    fecha_str = request.GET.get('fecha')
    if fecha_str:
        try:
            anio, mes, dia = map(int, fecha_str.split('-'))
            fecha_actual = date(anio, mes, dia)
        except ValueError:
            fecha_actual = hoy
    else:
        fecha_actual = hoy

    fecha_actual = siguiente_dia_habil(fecha_actual)

    if request.method == 'POST':
        tarea_id = request.POST.get('tarea_id')
        if tarea_id:
            tarea = get_object_or_404(Task, id=tarea_id, activo=True)
            check, created = TaskCheck.objects.get_or_create(
                tarea=tarea,
                fecha=fecha_actual,
                defaults={
                    'completada': True,
                    'actualizado_por': request.user,
                }
            )

            if not created:
                check.completada = not check.completada
                check.actualizado_por = request.user
                check.save()

            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                total = Task.objects.filter(activo=True).count()
                realizadas = TaskCheck.objects.filter(
                    fecha=fecha_actual, completada=True, tarea__activo=True
                ).count()
                return JsonResponse({
                    'tarea_id': tarea.id,
                    'completada': check.completada,
                    'total_tareas': total,
                    'realizadas': realizadas,
                    'pendientes': total - realizadas,
                    'porcentaje': round(realizadas / total * 100, 1) if total else 0,
                })

        return redirect(f"{reverse('checklist:inicio')}?fecha={fecha_actual.isoformat()}")

    # Materializar una sola vez las tareas y los estados del día.
    # Reduce las consultas remotas a Aiven para una carga más rápida.
    tareas = list(Task.objects.filter(activo=True).order_by('modulo', 'orden', 'nombre'))
    checks_map = {
        check.tarea_id: check
        for check in TaskCheck.objects.filter(
            fecha=fecha_actual, tarea__activo=True
        )
    }

    # Iconos visuales definidos por módulo y orden; no se guardan en la base.
    iconos_tareas = {
        'SISTEMAS': ('whatsapp', 'carrito', 'mensaje', 'herramienta'),
        'LAYOUT': ('estanteria', 'limpieza', 'mostrador', 'panel', 'luz',
                   'envio', 'bano', 'fachada'),
        'DEPOSITO': ('estanteria', 'limpieza', 'pasillo', 'luz', 'cajas'),
    }
    iconos_modulos = {
        'SISTEMAS': 'sistemas',
        'LAYOUT': 'tienda',
        'DEPOSITO': 'deposito',
    }

    modulos = []
    for modulo_key, modulo_label in [
        ('SISTEMAS', 'SISTEMAS'),
        ('LAYOUT', 'LAYOUT'),
        ('DEPOSITO', 'DEPÓSITO'),
    ]:
        tareas_modulo = []
        for tarea in tareas:
            if tarea.modulo != modulo_key:
                continue
            check = checks_map.get(tarea.id)
            tareas_modulo.append({
                'id': tarea.id,
                'nombre': tarea.nombre,
                'icono': iconos_tareas[modulo_key][tarea.orden - 1]
                    if 1 <= tarea.orden <= len(iconos_tareas[modulo_key])
                    else 'tarea',
                'completada': check.completada if check else False,
            })

        realizadas_modulo = sum(1 for item in tareas_modulo if item['completada'])
        total_modulo = len(tareas_modulo)

        modulos.append({
            'realizadas': realizadas_modulo,
            'total': total_modulo,
            'porcentaje': round(realizadas_modulo / total_modulo * 100, 1)
                if total_modulo else 0,
            'codigo': modulo_key,
            'nombre': modulo_label,
            'icono': iconos_modulos[modulo_key],
            'tareas': tareas_modulo,
        })

    dias_mes = dias_habiles_del_mes(fecha_actual.year, fecha_actual.month)

    # Una única consulta agregada para los indicadores del calendario.
    # No cambia estados ni guarda valores adicionales en la base.
    avances_mes = dict(
        TaskCheck.objects.filter(
            fecha__year=fecha_actual.year,
            fecha__month=fecha_actual.month,
            completada=True,
            tarea__activo=True,
        ).values('fecha').annotate(cantidad=Count('id'))
        .values_list('fecha', 'cantidad')
    )
    dias_calendario = [
        {
            'fecha': dia,
            'realizadas': avances_mes.get(dia, 0),
            'completo': len(tareas) > 0 and avances_mes.get(dia, 0) >= len(tareas),
        }
        for dia in dias_mes
    ]

    total_tareas = len(tareas)
    realizadas = sum(1 for check in checks_map.values() if check.completada)
    pendientes = total_tareas - realizadas
    porcentaje = round((realizadas / total_tareas) * 100, 1) if total_tareas else 0

    contexto = {
        'fecha_actual': fecha_actual,
        'modulos': modulos,
        'dias_mes': dias_mes,
        'dias_calendario': dias_calendario,
        'total_tareas': total_tareas,
        'realizadas': realizadas,
        'pendientes': pendientes,
        'porcentaje': porcentaje,
        # Navegación interna: devolver solo <main>, sin repetir CSS ni JavaScript.
        'fragment': request.headers.get('X-Requested-With') == 'XMLHttpRequest',
    }
    return render(request, 'checklist/day.html', contexto)