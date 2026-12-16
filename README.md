# Notas autodestructivas

Aplicación web en Flask para crear notas de un solo uso. El contenido se guarda
en Redis con un tiempo de expiración y se elimina cuando el destinatario confirma
su apertura.

## Requisitos

- Docker Engine
- Docker Compose v2

## Ejecución

Para levantar la aplicación con la configuración del proyecto:

```sh
docker compose up -d
```

La aplicación queda disponible en `http://localhost:8001`. Para que los enlaces
generados apunten al entorno local, inicia Compose con:

```sh
BASE_URL=http://localhost:8001 docker compose up -d
```

El valor predeterminado de `BASE_URL` corresponde al despliegue institucional.
La configuración de Caddy está en [`Caddyfile`](./Caddyfile).

## Configuración

Compose configura la conexión a Redis, la URL base de los enlaces y el tiempo
de expiración predeterminado (`DEFAULT_TTL_SECONDS`). Los tiempos elegidos al
crear una nota se limitan a un mínimo de 60 segundos y un máximo de 30 días.

Para detener los servicios:

```sh
docker compose down
```
