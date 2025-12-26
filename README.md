# URL Shortener API

High-performance, asynchronous URL shortening service built with Python, FastAPI, and MongoDB. Designed with a focus on scalability, clean architecture, and security.

## Key Features

*   **High Performance:** Built on FastAPI for high throughput and low latency using asynchronous I/O.
*   **Scalable Storage:** MongoDB integration for flexible and scalable data persistence.
*   **Secure Authentication:** robust JWT (JSON Web Token) implementation with SHA256 + Bcrypt password hashing.
*   **URL Management:** Custom expiration times and access tracking analytics.
*   **Clean Architecture:** Modular design following Service Layer pattern and Dependency Injection.
*   **Containerization:** Docker Compose configuration for easy database orchestration.
*   **Testing:** Comprehensive integration test suite using Pytest and Mongomock.

## Tech Stack

*   **Language:** Python 3.9+
*   **Framework:** FastAPI
*   **Database:** MongoDB (pymongo)
*   **Authentication:** Python-Jose, Passlib (Bcrypt)
*   **Validation:** Pydantic
*   **Testing:** Pytest, Mongomock
*   **Infrastructure:** Docker, Docker Compose

## Architecture

The application follows a layered architecture to ensure separation of concerns and maintainability:

*   **Routes (`/routes`):** Handles HTTP requests and responses.
*   **Services (`/service`):** Contains business logic and database interactions.
*   **Models (`/models`):** Pydantic models for data validation and serialization.
*   **Dependencies (`dependencies.py`):** Manages dependency injection for services and authentication.

## Getting Started

### Prerequisites

*   Python 3.9+
*   Docker & Docker Compose

### Installation

1.  Clone the repository:
    ```bash
    git clone <repository-url>
    cd api-url-shortener
    ```

2.  Create a virtual environment and install dependencies:
    ```bash
    python -m venv env
    source env/bin/activate  # On Windows: env\Scripts\activate
    pip install -r app/requirements.txt
    ```

3.  Configure environment variables:
    Copy `.env.example` to `.env` and adjust settings as needed.

### Running the Application

1.  Start the MongoDB container:
    ```bash
    cd database-docker-compose
    docker-compose up -d
    cd ..
    ```

2.  Run the FastAPI server:
    ```bash
    uvicorn app.main:app --reload
    ```

The API will be available at `http://localhost:8000`.
Interactive documentation is available at `http://localhost:8000/docs`.

### Running Tests

Execute the integration test suite:

```bash
pytest
```
