# Use official Python 3.13 slim image for a small, beginner-friendly container
FROM python:3.13-slim

# Prevent Python from writing .pyc files and ensure logs stream immediately
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Install Python dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Django project files into the container
COPY . .

# Document the port Django's development server listens on
EXPOSE 8000

# Default startup command (intended for local classroom learning, not production)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
