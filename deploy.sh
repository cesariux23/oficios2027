#!/bin/bash
set -e  # Detiene el script si cualquier comando falla

# 1. Compilar el proyecto (ajusta la ruta si ejecutas el script desde otra carpeta)
cd ../
npm run build

# 2. Reemplazar el directorio de producción de forma limpia
sudo rm -rf /var/www/ivea/oficios
sudo cp -r dist /var/www/ivea/oficios

# 3. Asegurar permisos para Nginx
sudo chown -R www-data:www-data /var/www/ivea/oficios

echo "Despliegue completado en /var/www/ivea/oficios"
