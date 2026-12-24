# Languages and frameworks

## Frontend
Flutter
- State management: Riverpod (reason: dependencies are easy to swap out in tests)
- Routing: go_router (reason: it is maintained by the Flutter team)
- HTTP client: dio (reason: shared handling can be plugged in; it is used to refresh the token on a 401)
- Google login: google_sign_in
- Token storage: flutter_secure_storage

## Backend
Python
FastAPI
- ORM: SQLAlchemy (reason: it has a long track record with PostgreSQL)
- Tests: pytest, Ruff, mypy

## DB
PostgreSQL

# External APIs and libraries
- Google authentication (ID Token)
- When adopting a library, check its current support status and version
