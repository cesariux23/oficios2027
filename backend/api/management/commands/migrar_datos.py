import csv
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from api.models import Area, Departamento, Perfil  # Ajusta si tu modelo de perfil tiene otro nombre

class Command(BaseCommand):
    help = 'Migra Áreas, Departamentos y Usuarios conservando sus IDs originales'

    def add_arguments(self, parser):
        parser.add_argument('--areas', type=str, help='Ruta a areas.csv')
        parser.add_argument('--deptos', type=str, help='Ruta a departamentos.csv')
        parser.add_argument('--usuarios', type=str, help='Ruta a usuarios.csv')

    def handle(self, *args, **options):
        with transaction.atomic():
            # 1. Migrar Áreas
            if options['areas']:
                with open(options['areas'], encoding='utf-8-sig') as f:
                    for row in csv.DictReader(f):
                        Area.objects.update_or_create(
                            id=int(row['id']),
                            defaults={
                                'nombre': row['nombre'].strip().upper(),
                                'siglas': row['siglas'].strip().upper(),
                                'activo': True,
                            }
                        )
                self.stdout.write(self.style.SUCCESS('Áreas migradas correctamente.'))

            # 2. Migrar Departamentos
            if options['deptos']:
                with open(options['deptos'], encoding='utf-8-sig') as f:
                    for row in csv.DictReader(f):
                        Departamento.objects.update_or_create(
                            id=int(row['id']),
                            defaults={
                                'nombre': row['nombre'].strip().upper(),
                                'siglas': row['siglas'].strip().upper(),
                                'area_id': int(row['area_id']),
                                'activo': True,
                            }
                        )
                self.stdout.write(self.style.SUCCESS('Departamentos migrados correctamente.'))

            # 3. Migrar Usuarios y sus Perfiles
            if options['usuarios']:
                with open(options['usuarios'], encoding='utf-8-sig') as f:
                    for row in csv.DictReader(f):
                        username = row['username'].strip()
                        raw_pass = row['password'].strip()
                        area_id = int(row['idArea']) if row['idArea'] and row['idArea'] != 'NULL' else None
                        depto_id = int(row['idDepartamento']) if row['idDepartamento'] and row['idDepartamento'] != 'NULL' else None

                        user, created = User.objects.get_or_create(
                            username=username,
                            defaults={
                                'first_name': row['nombre'].strip().upper(),
                                'last_name': row['apellidos'].strip().upper(),
                                'is_active': True,
                                'is_staff': username == 'admin',
                                'is_superuser': username == 'admin',
                            }
                        )

                        # Si ya es un hash de Django lo asigna directo; si es texto plano lo encripta
                        if raw_pass.startswith('pbkdf2_'):
                            user.password = raw_pass
                        else:
                            user.set_password(raw_pass)
                        user.save()

                        Perfil.objects.update_or_create(
                            user=user,
                            defaults={
                                'area_id': area_id,
                                'departamento_id': depto_id,
                            }
                        )

                self.stdout.write(self.style.SUCCESS('Usuarios y perfiles migrados correctamente.'))
