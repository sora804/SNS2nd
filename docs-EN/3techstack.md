# Language & framework

## frontend
flutter
- State management: Riverpod (reason: dependencies are easy to swap in tests)
- Routing: go_router (reason: provided by the Flutter team)
- HTTP client: dio (reason: common handling can be plugged in. Used for token refresh on 401)
- Google login: google_sign_in
- Token storage: flutter_secure_storage

## backend
python
fastapi
- ORM: SQLAlchemy (reason: many proven uses with PostgreSQL)
- Tests: pytest, Ruff, mypy

## DB
PostgreSQL

# External APIs and libraries
- Google authentication (ID Token)
- Check the latest support status and versions when adopting
