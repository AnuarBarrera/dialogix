# Use an official Python runtime as a parent image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set work directory
WORKDIR /app

# Install dependencies for system packages if needed
# e.g., postgresql-client to use pg_dump or psql
RUN apt-get update && apt-get install -y postgresql-client && rm -rf /var/lib/apt/lists/*

# Copy only the requirements file to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Expose port 8000
EXPOSE 8000

# Run entrypoint script
# Using an entrypoint allows running migrations before starting the server
ENTRYPOINT ["/app/entrypoint.sh"]
# CMD ["gunicorn", "saas_chatbot.wsgi:application", "--bind", "0.0.0.0:8000"]
