from django.contrib import admin
from .models import Task, TaskCheck


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('modulo', 'nombre', 'orden', 'activo')
    list_filter = ('modulo', 'activo')
    search_fields = ('nombre',)


@admin.register(TaskCheck)
class TaskCheckAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'tarea', 'completada', 'actualizado_por', 'actualizado_en')
    list_filter = ('fecha', 'completada', 'tarea__modulo')
    search_fields = ('tarea__nombre',)