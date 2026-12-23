# Detailed design
Break down `2system-design.md` (structure, API, tables) and `3techstack.md` (Flutter / Python / PostgreSQL) into code units.
Three parts: "Common", "backend (Python)", "frontend (Flutter)". The TDD process and order are in `5how-to-code.md`.
Technology follows `3techstack.md` (backend: FastAPI + SQLAlchemy, frontend: Riverpod, go_router, dio).
Error codes, JSON types, and photo limits are already decided in "API design" of `2system-design.md`; this document follows them.

## Common

### 1. System context diagram
```mermaid
flowchart LR
    User["User"] --> App["Flutter app"]
    App -->|HTTPS + JWT| System["SNS backend"]
    App -->|Login| Google["Google"]
    System -->|ID Token verification| Google
```
- The only external touchpoints are "User" and "Google" (reason: notifications, search, and external delivery are out of scope)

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
- There are two containers, backend and db (follows "Containers" in `2system-design.md`)

## backend (Python)

### 1. Directory structure
```
backend/
  app/
    api/            # Routing, request/response types, JWT verification, error conversion
      routers/      # auth, users, posts, photos, follows, reactions, timeline, conversations
      dependencies.py  # Authentication, current time, getting the service set, receiving page conditions
      errors.py     # Conversion from domain exceptions to the common error body (one place)
    services/       # Use cases (1 operation = 1 class/function)
      service_set.py   # The set of services used in one request
    domain/         # Entities, rules, interfaces such as repositories
      pagination.py    # PageQuery, Page, fetch_page (common list handling)
    infra/          # DB implementation, photo storage, Google verification implementation
    config.py       # Loading environment variables and constants (24 hours, page limit, etc.)
    service_factory.py  # Assemble the service set from a DB session (shared by production and tests)
    main.py         # Startup only (assembles the app from the given parts)
    conftest.py     # Client for API tests (in-memory SQLite, only Google is a fake)
  pyproject.toml    # Settings for ruff, mypy, pytest
```
- Reason: separate directories per layer so the dependency rule (next section) can be checked by imports
- Put each test as `<name of the file under test>_test.py` in the same directory as the file under test (e.g. `services/auth_service_test.py`. CLAUDE.md). Reason: the file and its test sit side by side and are easy to find
- Integration tests (api + DB) follow the same rule and sit next to the target file in `api/routers/`
- Test fakes go in `fakes.py` in the directory of the layer that uses them (e.g. `services/fakes.py`). Excluded from coverage

### 2. Dependency rule
```
api → services → domain ← infra
```
- `domain` depends on nothing (does not know frameworks or the DB)
- `services` use only the interfaces of `domain`. They do not import `infra` directly
- `infra` implements the interfaces of `domain`
- `api` passes the `infra` implementations to `services` at startup (dependency injection)
- Reason: even if the DB or photo storage changes (Docker volume → S3, etc.), `domain` and `services` do not need to change ("Undecided" in `2system-design.md`)
- Check: write a test that inspects imports per layer (CI section of `2system-design.md`)
- Do not create dedicated functions for logging or error handling; write them inline where they occur (CLAUDE.md)

### 3. Classes and functions to prepare

#### domain
| Name | Kind | Role |
|---|---|---|
| User / Post / Photo / Message | Entity | Correspond to the tables in `2system-design.md` |
| Follow / Reaction / RefreshToken | Entity | Same as above. Reaction has no kind (like only) |
| PostView / PhotoFile / Conversation | Value | Units returned to the screen. PostView is post + author + reaction count + whether the viewer has reacted |
| PageQuery / Page / fetch_page | Value / function | Common list handling. Clamp the count to the limit, fetch one extra to decide whether there is more, and build `next_cursor` |
| PhotoRules | Class | Validates photo format (JPEG, PNG) and size (5MB). The format is determined by the leading bytes, and the format (Content-Type) is returned |
| DeletionPolicy | Class | Decides whether deletion is allowed (owner only → within 24 hours, in this order. Allowed up to exactly 24 hours later). Shared by posts and DMs |
| FollowPolicy | Class | Forbids following yourself |
| UserRepository etc. | Interface | Save and get. One per table (User / Post / Photo / Follow / Reaction / Message / RefreshToken) |
| PhotoStorage | Interface | Save and get photo files |
| GoogleTokenVerifier | Interface | Verifies the ID Token |
| AccessTokenIssuer / AccessTokenVerifier / TokenHasher / RefreshTokenGenerator | Interface | Issue and verify the JWT, hash tokens, generate refresh tokens (so they can be replaced with fakes in tests) |
| DomainError family | Exception | NotFound / Forbidden / Expired / Invalid / Unauthorized. The API converts them to 404 `not_found` / 403 `forbidden` / 409 `deletion_expired` / 422 `invalid_input` (401 `unauthorized` is returned by JWT verification) |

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
| PostViewBuilder | build (adds author, reaction count, and my_reaction to posts. Shared by posts, replies, and timeline) |
| ServiceSet | The set of the services above (assembled with 1 request = 1 DB session) |

- A service with 4 or more parts receives them grouped in a `*Dependencies` class (`AuthDependencies`, `PostDependencies`)

#### infra
- `Sql*Repository` (implementations of each repository), `VolumePhotoStorage` (rejects access outside the root with `../`), `GoogleIdTokenVerifier`, `JwtIssuer` (issue and verify), `Sha256TokenHasher`, `SecureRefreshTokenGenerator`
- `database.py`: ORM models and `UtcDateTime` (stored in UTC, read back with a time zone)

#### Common conventions
- At most 3 arguments. If more are needed, group them into an input class (CLAUDE.md)
- The common parts of the API (logged-in user, service, current time) are grouped in `ServiceContext[S]` (to keep arguments to 3 or fewer)
- Pass the current time as the argument `now` (reason: to reproduce the 24-hour boundary in tests. `5how-to-code.md`)
- Put numbers in constants in `config.py` (e.g. `DELETABLE_HOURS = 24`, `PAGE_LIMIT_MAX = 20`, `ACCESS_TOKEN_MINUTES = 15`, `REFRESH_TOKEN_DAYS = 30`, `PHOTO_MAX_BYTES` (5MB))
- The error body is `{"error": {"code", "message"}}` for all APIs. The conversion is consolidated in one exception handler in `api` (shared handling. Logs are written inline where they occur)

### 4. Function input / output (types)
`CurrentUserId` is the `UUID` taken from the JWT. `Page[T]` is `items: list[T]` and `next_cursor: datetime | None`.
When there are 4 or more inputs, group them into an `*Input` class.

#### domain (rules)
| Function | input | output | Failure |
|---|---|---|---|
| DeletionPolicy.ensure_deletable | DeletionTarget(owner_id, created_at), actor_id: UUID, now | None | Another user → Forbidden, over 24 hours → Expired |
| FollowPolicy.ensure_followable | follower_id: UUID, followee_id: UUID | None | Same user → Invalid |

#### services
`now` is the current time (passed by the API). `viewer_id` is the ID of the person viewing (used to judge `my_reaction`).

| Method | input | output | Failure |
|---|---|---|---|
| AuthService.login_with_google | id_token: str, now | TokenPair(access, refresh) | Invalid or expired → 401 |
| AuthService.refresh_tokens | refresh_token: str, now | TokenPair (the old token is revoked) | Invalid, expired, or revoked → 401 |
| AuthService.logout | refresh_token: str, now | None | None (idempotent) |
| UserService.get_user | user_id: UUID | User | 404 |
| UserService.update_profile | user_id: UUID, ProfileInput(display_name?, bio?, avatar_photo_id?) | User | 404, invalid input 422, another user's photo 403 |
| PostService.create_post | author_id: UUID, PostInput(body, photo_id?, parent_id?), now | PostView | Empty or too long text 422, no parent/photo 404, another user's photo 403 |
| PostService.get_post | post_id: UUID, viewer_id: UUID | PostView | 404 |
| PostService.delete_post | post_id: UUID, actor_id: UUID, now | None | 404 / 403 / 409 |
| PostService.list_replies | post_id: UUID, PageQuery, viewer_id | Page[PostView] (oldest first) | No parent 404 |
| PostService.list_user_posts | user_id: UUID, PageQuery, viewer_id | Page[PostView] (excluding replies, newest first) | User missing 404 |
| PhotoService.upload_photo | owner_id: UUID, PhotoInput(content), now | Photo (the API returns `photo_id`) | Format/size violation 422 |
| PhotoService.get_photo | photo_id: UUID | PhotoFile (info + body bytes) | 404 |
| FollowService.follow | follower_id: UUID, followee_id: UUID, now | None (idempotent) | Target missing 404, self 422 |
| FollowService.unfollow | follower_id: UUID, followee_id: UUID | None | None (idempotent) |
| FollowService.list_following / list_followers | user_id: UUID, PageQuery | Page[User] (newest follow first) | User missing 404 |
| ReactionService.set_reaction | user_id: UUID, post_id: UUID, now | None (do nothing if it already exists. The API returns 204) | Post missing 404 |
| ReactionService.remove_reaction | user_id: UUID, post_id: UUID | None (the API returns 204) | None (idempotent) |
| TimelineService.get_timeline | user_id: UUID, PageQuery | Page[PostView] | None (empty if following nobody) |
| MessageService.send_message | sender_id: UUID, MessageInput(recipient_id, body), now | Message | Recipient missing 404, empty/too long/to self 422 |
| MessageService.list_conversations | user_id: UUID | list[Conversation(peer, latest message)] (not paginated) | None |
| MessageService.list_messages | user_id: UUID, peer_id: UUID, PageQuery | Page[Message] (newest first) | None (only the parties' messages are fetched, so others' do not appear) |
| MessageService.delete_message | message_id: UUID, actor_id: UUID, now | None | 404 / 403 / 409 |

- The request/response types (JSON shape), error codes, and photo limits are already decided in "API design" of `2system-design.md`. The failure column here follows them
- Deletion is logical deletion (`deleted_at`). Deleted items are treated as 404 (`2system-design.md`)


## frontend (Flutter)
Screens, transitions, authentication, and error display follow "Flutter (frontend) design" in `2system-design.md`. Here we break them down into code units.
Rules (24 hours, permissions) are decided by the API; the app only handles display and input.

### 1. Dependency rule
```
presentation → domain ← data
```
- Screens (presentation) use only the repositories (interfaces) of `domain` and do not call dio directly
- `data` implements `domain`, and `app.dart` assembles it and passes it to Riverpod Providers
- Check: write a test that inspects imports per layer (same idea as backend)

### 2. Directory structure
```
frontend/lib/
  core/
    api/        # ApiClient (dio), adding the auth header, refresh on 401 (TokenRefresher)
    storage/    # TokenStorage (flutter_secure_storage)
    error/      # AppError, ApiErrorMapper
    config.dart # Connection URL (--dart-define), constants
  features/
    auth/ users/ posts/ follows/ messages/
      data/ domain/ presentation/
  app.dart      # Routing (go_router), assembling Providers
  main.dart     # Startup only
frontend/test/  # Same structure as lib
```
- Photos, reactions, threads, and timeline are included in `posts/` (because the API is under `/posts`)

### 3. Classes to prepare
| Location | Class | Role |
|---|---|---|
| core/api | ApiClient | Sends HTTP. Adds `Authorization: Bearer` |
| core/api | TokenRefresher | Runs refresh only once on 401 and merges simultaneous 401s into one (because the old token becomes invalid at every refresh) |
| core/storage | TokenStorage | Saves, gets, and deletes the JWT and refresh token |
| core/error | AppError / ApiErrorMapper | Converts `error.code` into kinds such as `unauthorized`. Screens branch on the kind |
| features/*/domain | User / Post / Message / Conversation / Page&lt;T&gt; | Models for screens (JSON types are in `2system-design.md`) |
| features/*/domain | AuthRepository / UserRepository / PostRepository / FollowRepository / MessageRepository | Interfaces |
| features/*/data | Api*Repository | Implementations of the above. Hold the JSON ↔ model conversion |
| features/*/presentation | *Notifier (Riverpod), *Screen | State management and screens. One Notifier per screen |

- State is one of three: loading, success, failure. Lists hold `next_cursor` and fetch the next page at the end
- Numbers and URLs go in constants in `config.dart` or `--dart-define`. Do not hard-code them
- At most 3 arguments. If more are needed, group them into an input class (CLAUDE.md)

### 4. Input / output of main functions
| Function | input | output | Failure |
|---|---|---|---|
| AuthRepository.loginWithGoogle | idToken: String | TokenPair | unauthorized |
| AuthRepository.logout | none | void (delete tokens and go to the login screen) | None (delete local tokens even on failure) |
| UserRepository.getUser | userId: String | User | notFound |
| UserRepository.updateProfile | ProfileInput | User | invalidInput |
| PostRepository.createPost | PostInput(body, photoId?, parentId?) | Post | invalidInput / notFound |
| PostRepository.uploadPhoto | PhotoInput(path) | photoId: String | invalidInput (format/size violation) |
| PostRepository.deletePost | postId: String | void | forbidden / notFound / deletionExpired |
| PostRepository.getTimeline | PageQuery(cursor?, limit) | Page&lt;Post&gt; | unauthorized |
| PostRepository.setReaction / removeReaction | postId: String | void | notFound |
| FollowRepository.follow / unfollow | userId: String | void | notFound / invalidInput |
| MessageRepository.sendMessage | userId: String, body: String | Message | notFound / invalidInput |
| MessageRepository.listConversations | none | List&lt;Conversation&gt; | unauthorized |

- Failures are returned as kinds of `AppError`, and screens branch according to the "Error display" table in `2system-design.md`
- The delete button visibility check uses `createdAt` only for appearance. The API's 409 is the authority for rejection

### 5. Tests
- Unit: repositories, Notifiers, TokenRefresher. Replace ApiClient with a fake. Write both success and failure cases
- Widget: screen display, input, error display (`flutter test`)
- Pass time as an argument (to reproduce the look at the 24-hour boundary)
- No E2E. Checking on real devices and emulators is manual
