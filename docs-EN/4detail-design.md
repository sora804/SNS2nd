# Detailed design
This document breaks `2system-design.md` (structure, API, tables) and `3techstack.md` (Flutter / Python / PostgreSQL) down into units of code.
It has three parts: "Common", "Backend (Python)", and "Frontend (Flutter)". The TDD process and order are in `5how-to-code.md`.
The technology follows `3techstack.md` (backend: FastAPI + SQLAlchemy; frontend: Riverpod, go_router, dio).
Error codes, JSON types, and photo limits were already decided in "API design" in `2system-design.md`, and this document follows them.

## Common

### 1. System context diagram
```mermaid
flowchart LR
    User["User"] --> App["Flutter app"]
    App -->|HTTPS + JWT| System["SNS backend"]
    App -->|Login| Google["Google"]
    System -->|ID Token verification| Google
```
- The system touches only two outside parties, the user and Google (reason: notifications, search, and external delivery are out of scope)

### 2. Dependency diagram (container diagram)
```mermaid
flowchart LR
    App["Flutter app<br/>(not containerized)"] -->|HTTPS| API
    subgraph backend container
        API["API (Python)"]
        Vol[("Photo volume")]
        API --> Vol
    end
    subgraph db container
        DB[("PostgreSQL<br/>production / test")]
    end
    API --> DB
```
- There are two containers, backend and db (see "Containers" in `2system-design.md`)

## Backend (Python)

### 1. Directory structure
```
backend/
  app/
    api/            # Routing, request/response types, JWT verification, error conversion
      routers/      # auth, users, posts, photos, follows, reactions, timeline, conversations
      dependencies.py  # Authentication, current time, getting the service set, reading page parameters
      errors.py     # Converts domain exceptions to the common error body (in one place)
    services/       # Use cases (one operation = one class or function)
      service_set.py   # The set of services used in one request
    domain/         # Entities, rules, and interfaces such as repositories
      pagination.py    # PageQuery, Page, fetch_page (shared list handling)
    infra/          # DB implementation, photo storage, Google verification
    config.py       # Reads environment variables and holds constants (24 hours, page limit, etc.)
    service_factory.py  # Builds the service set from a DB session (shared by production and tests)
    main.py         # Startup only (builds the app from the parts it is given)
    conftest.py     # Client for API tests (in-memory SQLite; only Google is a fake)
  pyproject.toml    # Settings for ruff, mypy, and pytest
```
- Reason: each layer has its own directory, so the dependency rule (next section) can be checked by looking at imports
- Put each test next to the file it tests, named `<name of the file under test>_test.py` (for example `services/auth_service_test.py`; see CLAUDE.md). Reason: a file and its test sit side by side and are easy to find
- Integration tests (API + DB) follow the same rule and sit next to the target file in `api/routers/`
- Test fakes go in `fakes.py` in the directory of the layer that uses them (for example `services/fakes.py`). They are excluded from coverage

### 2. Dependency rule
```
api → services → domain ← infra
```
- `domain` depends on nothing (it knows nothing about frameworks or the DB)
- `services` use only the interfaces in `domain`. They never import `infra` directly
- `infra` implements the interfaces in `domain`
- At startup, `api` passes the `infra` implementations to `services` (dependency injection)
- Reason: even if the DB or the photo storage changes (Docker volume → S3, for example), `domain` and `services` stay the same (see "Undecided" in `2system-design.md`)
- Check: a test that inspects the imports of each layer (see the CI section of `2system-design.md`)
- Do not make dedicated functions for logging or error handling. Write them inline where they happen (CLAUDE.md)

### 3. Classes and functions to prepare

#### domain
| Name | Kind | Role |
|---|---|---|
| User / Post / Photo / Message | Entity | Match the tables in `2system-design.md` |
| Follow / Reaction / RefreshToken | Entity | Same as above. Reaction has no kind (like only) |
| PostView / PhotoFile / Conversation | Value | What is returned to the screen. PostView is a post + its author + the reaction count + whether the viewer has reacted |
| PageQuery / Page / fetch_page | Value / function | Shared list handling. Clamps the count to the limit, fetches one extra item to see whether there is a next page, and builds `next_cursor` |
| PhotoRules | Class | Checks the photo format (JPEG, PNG) and size (5MB). The format is decided from the first bytes, and the format (Content-Type) is returned |
| DeletionPolicy | Class | Decides whether deletion is allowed: first that the user is the owner, then that it is within 24 hours (exactly 24 hours is still allowed). Shared by posts and DMs |
| FollowPolicy | Class | Forbids following yourself |
| UserRepository etc. | Interface | Save and get. One per table (User / Post / Photo / Follow / Reaction / Message / RefreshToken) |
| PhotoStorage | Interface | Save and get photo files |
| GoogleTokenVerifier | Interface | Verifies the ID Token |
| AccessTokenIssuer / AccessTokenVerifier / TokenHasher / RefreshTokenGenerator | Interface | Issue and verify the JWT, hash tokens, and generate refresh tokens (so tests can swap in fakes) |
| DomainError family | Exception | NotFound / Forbidden / Expired / Invalid / Unauthorized. The API converts them to 404 `not_found`, 403 `forbidden`, 409 `deletion_expired`, and 422 `invalid_input` (401 `unauthorized` comes from JWT verification) |

#### services
| Class | Main methods |
|---|---|
| AuthService | login_with_google, refresh_tokens, logout |
| UserService | get_user, update_profile |
| PostService | create_post, get_post, delete_post, list_replies, list_user_posts |
| PhotoService | upload_photo, get_photo |
| FollowService | follow, unfollow, list_following, list_followers |
| ReactionService | set_reaction, remove_reaction |
| TimelineService | get_timeline |
| MessageService | send_message, list_conversations, list_messages, delete_message |
| PostViewBuilder | build (adds the author, reaction count, and my_reaction to posts. Shared by posts, replies, and the timeline) |
| ServiceSet | All of the services above (built per request, with one DB session per request) |

- A service that needs 4 or more parts takes them grouped in a `*Dependencies` class (`AuthDependencies`, `PostDependencies`)

#### infra
- `Sql*Repository` (the implementation of each repository), `VolumePhotoStorage` (rejects paths that use `../` to leave the root), `GoogleIdTokenVerifier`, `JwtIssuer` (issues and verifies), `Sha256TokenHasher`, `SecureRefreshTokenGenerator`
- `database.py`: the ORM models and `UtcDateTime` (stored in UTC and read back with a time zone)

#### Common conventions
- At most 3 arguments. If more are needed, group them into an input class (CLAUDE.md)
- The parts that every API endpoint needs (the logged-in user, the service, and the current time) are grouped in `ServiceContext[S]`, which keeps the argument count at 3 or fewer
- The current time is passed in as the argument `now`. Reason: tests can then reproduce the 24-hour boundary (see `5how-to-code.md`)
- Numbers go in constants in `config.py` (for example `DELETABLE_HOURS = 24`, `PAGE_LIMIT_MAX = 20`, `ACCESS_TOKEN_MINUTES = 15`, `REFRESH_TOKEN_DAYS = 30`, `PHOTO_MAX_BYTES` (5MB))
- Every API returns errors as `{"error": {"code", "message"}}`. The conversion lives in one exception handler in `api` (shared handling; logs are written inline where they happen)

### 4. Function inputs and outputs (types)
`CurrentUserId` is the `UUID` taken from the JWT. `Page[T]` has `items: list[T]` and `next_cursor: datetime | None`.
When a function would take 4 or more inputs, group them in an `*Input` class.

#### domain (rules)
| Function | input | output | Failure |
|---|---|---|---|
| DeletionPolicy.ensure_deletable | DeletionTarget(owner_id, created_at), actor_id: UUID, now | None | Not the owner → Forbidden; over 24 hours → Expired |
| FollowPolicy.ensure_followable | follower_id: UUID, followee_id: UUID | None | Same user → Invalid |

#### services
`now` is the current time, passed in by the API. `viewer_id` is the ID of the person viewing, used to work out `my_reaction`.

| Method | input | output | Failure |
|---|---|---|---|
| AuthService.login_with_google | id_token: str, now | TokenPair(access, refresh) | Invalid or expired → 401 |
| AuthService.refresh_tokens | refresh_token: str, now | TokenPair (the old token is revoked) | Invalid, expired, or revoked → 401 |
| AuthService.logout | refresh_token: str, now | None | None (idempotent) |
| UserService.get_user | user_id: UUID | User | 404 |
| UserService.update_profile | user_id: UUID, ProfileInput(display_name?, bio?, avatar_photo_id?) | User | 404; invalid input 422; another user's photo 403 |
| PostService.create_post | author_id: UUID, PostInput(body, photo_id?, parent_id?), now | PostView | Empty or too long text 422; parent or photo not found 404; another user's photo 403 |
| PostService.get_post | post_id: UUID, viewer_id: UUID | PostView | 404 |
| PostService.delete_post | post_id: UUID, actor_id: UUID, now | None | 404 / 403 / 409 |
| PostService.list_replies | post_id: UUID, PageQuery, viewer_id | Page[PostView] (oldest first) | Parent not found 404 |
| PostService.list_user_posts | user_id: UUID, PageQuery, viewer_id | Page[PostView] (replies excluded, newest first) | User not found 404 |
| PhotoService.upload_photo | owner_id: UUID, PhotoInput(content), now | Photo (the API returns `photo_id`) | Wrong format or size 422 |
| PhotoService.get_photo | photo_id: UUID | PhotoFile (info + file bytes) | 404 |
| FollowService.follow | follower_id: UUID, followee_id: UUID, now | None (idempotent) | Target not found 404; yourself 422 |
| FollowService.unfollow | follower_id: UUID, followee_id: UUID | None | None (idempotent) |
| FollowService.list_following / list_followers | user_id: UUID, PageQuery | Page[User] (most recently followed first) | User not found 404 |
| ReactionService.set_reaction | user_id: UUID, post_id: UUID, now | None (does nothing if the reaction already exists; the API returns 204) | Post not found 404 |
| ReactionService.remove_reaction | user_id: UUID, post_id: UUID | None (the API returns 204) | None (idempotent) |
| TimelineService.get_timeline | user_id: UUID, PageQuery | Page[PostView] | None (an empty list if you follow nobody) |
| MessageService.send_message | sender_id: UUID, MessageInput(recipient_id, body), now | Message | Recipient not found 404; empty or too long text, or sending to yourself, 422 |
| MessageService.list_conversations | user_id: UUID | list[Conversation(peer, latest message)] (not paginated) | None |
| MessageService.list_messages | user_id: UUID, peer_id: UUID, PageQuery | Page[Message] (newest first) | None (only messages between the two people are fetched, so nobody else's messages appear) |
| MessageService.delete_message | message_id: UUID, actor_id: UUID, now | None | 404 / 403 / 409 |

- The request and response types (JSON shapes), error codes, and photo limits were already decided in "API design" in `2system-design.md`. The Failure column follows them
- Deletion is logical deletion (`deleted_at`). A deleted item is treated as 404 (see `2system-design.md`)


## Frontend (Flutter)
Screens, transitions, authentication, and error display follow "Flutter (frontend) design" in `2system-design.md`. This part breaks them down into units of code.
The API decides the rules (24 hours, permissions). The app only handles display and input.

### 1. Dependency rule
```
presentation → domain ← data
```
- Screens (presentation) use only the repositories (interfaces) in `domain`, and never call dio directly
- `data` implements `domain`. `app.dart` assembles the pieces and passes them to the Riverpod providers
- Check: a test that inspects the imports of each layer (same idea as the backend)

### 2. Directory structure
```
frontend/lib/
  core/
    api/        # ApiClient (dio), adding the auth header, refresh on 401 (TokenRefresher)
    storage/    # TokenStorage (flutter_secure_storage)
    error/      # AppError, ApiErrorMapper
    config.dart # Connection URL (--dart-define) and constants
  features/
    auth/ users/ posts/ follows/ messages/
      data/ domain/ presentation/
  app.dart      # Routing (go_router) and assembling the providers
  main.dart     # Startup only
frontend/test/  # Same structure as lib
```
- Photos, reactions, threads, and the timeline live in `posts/` (because the API paths are under `/posts`)

### 3. Classes to prepare
| Location | Class | Role |
|---|---|---|
| core/api | ApiClient | Sends HTTP requests. Adds `Authorization: Bearer` |
| core/api | TokenRefresher | Refreshes only once on a 401, and merges simultaneous 401s into one refresh (because every refresh invalidates the old token) |
| core/storage | TokenStorage | Saves, reads, and deletes the JWT and the refresh token |
| core/error | AppError / ApiErrorMapper | Converts `error.code` into kinds such as `unauthorized`. Screens branch on the kind |
| features/*/domain | User / Post / Message / Conversation / Page&lt;T&gt; | Models for the screens (the JSON types are in `2system-design.md`) |
| features/*/domain | AuthRepository / UserRepository / PostRepository / FollowRepository / MessageRepository | Interfaces |
| features/*/data | Api*Repository | Implementations of the interfaces above. They convert between JSON and models |
| features/*/presentation | *Notifier (Riverpod), *Screen | State management and screens. One Notifier per screen |

- A screen's state is one of three: loading, success, or failure. A list keeps `next_cursor` and fetches the next page when you reach the end
- Numbers and URLs go in constants in `config.dart` or in `--dart-define`. Do not hard-code them
- At most 3 arguments. If more are needed, group them into an input class (CLAUDE.md)

### 4. Inputs and outputs of the main functions
| Function | input | output | Failure |
|---|---|---|---|
| AuthRepository.loginWithGoogle | idToken: String | TokenPair | unauthorized |
| AuthRepository.logout | none | void (deletes the tokens and goes to the login screen) | None (the local tokens are deleted even if this fails) |
| UserRepository.getUser | userId: String | User | notFound |
| UserRepository.updateProfile | ProfileInput | User | invalidInput |
| PostRepository.createPost | PostInput(body, photoId?, parentId?) | Post | invalidInput / notFound |
| PostRepository.uploadPhoto | PhotoInput(path) | photoId: String | invalidInput (wrong format or size) |
| PostRepository.deletePost | postId: String | void | forbidden / notFound / deletionExpired |
| PostRepository.getTimeline | PageQuery(cursor?, limit) | Page&lt;Post&gt; | unauthorized |
| PostRepository.setReaction / removeReaction | postId: String | void | notFound |
| FollowRepository.follow / unfollow | userId: String | void | notFound / invalidInput |
| MessageRepository.sendMessage | userId: String, body: String | Message | notFound / invalidInput |
| MessageRepository.listConversations | none | List&lt;Conversation&gt; | unauthorized |

- Failures come back as kinds of `AppError`, and screens react according to the "Error display" table in `2system-design.md`
- Whether to show the delete button is decided from `createdAt`, only for appearance. The API's 409 is what actually rejects a late deletion

### 5. Tests
- Unit tests: repositories, Notifiers, and TokenRefresher. Replace ApiClient with a fake. Write both success and failure cases
- Widget tests: what the screens show, input, and error display (`flutter test`)
- Pass the time in as an argument, so that the look at the 24-hour boundary can be reproduced
- No E2E tests. Checking on real devices and emulators is done by hand
