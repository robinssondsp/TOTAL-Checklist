from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Task(models.Model):
    MODULO_CHOICES = [
        ('SISTEMAS', 'SISTEMAS'),
        ('LAYOUT', 'LAYOUT'),
        ('DEPOSITO', 'DEPÓSITO'),
    ]

    modulo = models.CharField(max_length=20, choices=MODULO_CHOICES)
    nombre = models.CharField(max_length=100)
    orden = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['modulo', 'orden', 'nombre']

    def __str__(self):
        return f'{self.modulo} - {self.nombre}'


class TaskCheck(models.Model):
    tarea = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='checks')
    fecha = models.DateField()
    completada = models.BooleanField(default=False)
    actualizado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('tarea', 'fecha')
        ordering = ['fecha', 'tarea__modulo', 'tarea__orden']

    def __str__(self):
        estado = '✓' if self.completada else '✗'
        return f'{self.fecha} - {self.tarea.nombre} {estado}'