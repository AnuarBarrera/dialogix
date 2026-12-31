FROM python:3.12-slim

# Instalar Docker CLI y dependencias
RUN apt-get update && \
    apt-get install -y \
        ca-certificates \
        curl \
        gnupg \
        lsb-release \
    && rm -rf /var/lib/apt/lists/*

# Agregar la clave GPG oficial de Docker
RUN mkdir -p /etc/apt/keyrings && \
    curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Agregar el repositorio de Docker
RUN echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian \
    $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

# Instalar Docker CLI y Docker Compose Plugin
RUN apt-get update && \
    apt-get install -y \
        docker-ce-cli \
        docker-compose-plugin \
    && rm -rf /var/lib/apt/lists/*

# Crear grupo docker con el mismo GID del host y usuario
RUN groupadd -g 991 docker || true && \
    useradd -m -u 1000 autoscaler && \
    usermod -aG docker autoscaler

# Crear directorio de trabajo
WORKDIR /app

# Copiar requirements
COPY requirements.txt .

# Instalar dependencias Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el script del autoscaler
COPY autoscaler.py .

# Hacer ejecutable el script y cambiar ownership
RUN chmod +x autoscaler.py && \
    chown -R autoscaler:autoscaler /app

# Cambiar a usuario no-root
USER autoscaler

# Comando por defecto
CMD ["python", "autoscaler.py"]