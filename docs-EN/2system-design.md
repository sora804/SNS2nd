# What is the domain
- User: logs in with Google authentication, profile, settings. Viewing is for logged-in users only
- Post: a set of text and an optional photo. Can be deleted only within 24 hours of posting
- Thread: a post to another user's post (parent-child relation of posts)
- Follow: relation between users (the following side and the followed side)
- Reaction: a reaction to a post
- Message (DM): between users. Can be deleted only within 24 hours of posting. No approval
- Notification: out of scope
- Safety (block and report): out of scope

## Scope
- In scope: user, post, thread, follow, reaction, message
- Out of scope (this time): notification, block and report, search page
- Reason: narrow the scope because this is a portfolio

## Mapping of domains to pages
- Profile: user, follow
- Settings: user
- Timeline: post, thread, reaction, follow
- DM screen: message

## Data flow
- Described in "Overall diagram and data flow" below

Pages
Profile
Settings
Timeline

No search page for now


# Overall diagram and data flow

## Overall structure
```mermaid
flowchart LR
    App["Flutter app (iOS/Android)"] -->|HTTPS + JWT| API["backend API (Python)"]
    App -->|Google login| Google["Google"]
    API -->|ID Token verification| Google
    API --> DB[("PostgreSQL")]
    API --> Storage["Docker volume (photo files)"]
```
- The app does not connect to the DB directly and always goes through the API (reason: consolidate authorization and rules such as 24 hours in the API)
- No asynchronous processing (see "Asynchronous processing" below). Everything completes within the request

## Data flow
All decisions about permissions and rules are made by the API, and the app only handles display and input (reason: decisions on the app side can be tampered with).

### Login
```mermaid
sequenceDiagram
    participant A as App
    participant G as Google
    participant S as API
    participant D as DB
    A->>G: Log in with Google
    G-->>A: ID Token
    A->>S: POST /auth/google (ID Token)
    S->>G: Verify the ID Token
    S->>D: Look up the user by google_sub, create if absent
    S-->>A: JWT + refresh token
    Note over A,S: From here on, Authorization: Bearer JWT
    A->>S: POST /auth/refresh (refresh token)
    S-->>A: New JWT + new refresh token
```
- Failure: if the ID Token is invalid or expired, 401 (no JWT is issued)
- Failure: if the refresh token is invalid, expired, or revoked, 401 (make the user log in again)

### Post (with photo)
```mermaid
sequenceDiagram
    participant A as App
    participant S as API
    participant D as DB
    A->>S: POST /photos (image)
    S->>D: Register in photos
    S-->>A: photo_id
    A->>S: POST /posts (body, photo_id, parent_id optional)
    S->>D: Register in posts
    S-->>A: The created post
```
- Without a photo, omit the first two lines. A reply is the same flow with just `parent_id` added
- Failure: reject if the text is empty, the parent post does not exist, or the photo format or size is violated

### Read (Get)
When a GET arrives at the API, process in the following order. Errors are written to the log, and the API is told it is an error.

#### Timeline `GET /timeline`
Verify the JWT and extract the user ID
↓
From follows, get the IDs of the users I follow
↓
From posts, get 20 posts of those users, newest first (`parent_id IS NULL`, `deleted_at IS NULL`)
If there is a cursor (`created_at` of the last post), start from posts older than it
↓
Gather the author (users), photo, and reaction count
↓
Return the list of posts and the next cursor to the app

#### Replies `GET /posts/{id}/replies`
Check that the parent post exists (404 if not)
↓
From posts, get the posts with `parent_id = {id}`, oldest first
↓
Return the list and the next cursor

#### Conversations `GET /conversations`
From messages, get those where I am the sender or the recipient
↓
Group by the other party and keep only the latest one
↓
Return the other party's user info and the latest message

### Write (Post, Put, Delete)
All decisions about permissions and rules are made on the API side. On violation, return an error without writing to the DB.

#### Delete a post `DELETE /posts/{id}`
Check that the post exists (404 if not)
↓
Check that the requester is the author (403 if not)
↓
Check that it is within 24 hours of `created_at` (409 if exceeded. 24 hours is a constant)
↓
Record the current time in `deleted_at` and finish

#### Follow `PUT /users/{id}/follow`
Check that the target exists (404 if not)
↓
Check that it is not myself (reject if myself)
↓
Register in follows. If it already exists, do nothing (idempotent)

#### Reaction `PUT /posts/{id}/reaction`
Check that the post exists (404 if not)
↓
Register in reactions. If the same `(user_id, post_id)` already exists, do nothing (decided. Reason: there is only one kind, so overwriting gives the same result, which fits the idempotency of `PUT`)

#### Send a DM `POST /conversations/{id}/messages`
Check that the recipient user exists (404 if not)
↓
Check that the text is not empty
↓
Register in messages and return the created message

#### Delete a DM `DELETE /messages/{id}`
Check that the message exists
↓
Check that the requester is the sender
↓
Check that it is within 24 hours of `created_at`
↓
Record the current time in `deleted_at` and finish

### Common error flow
- No JWT, invalid, or expired: 401 (all except `POST /auth/google` and `POST /auth/refresh`)
- No permission (deleting another user's post, etc.): 403
- Target does not exist (including deleted): 404
- Deletion after 24 hours: 409 (decided. See "Error codes" in "API design")
- Invalid input (empty text, wrong photo format, etc.): 422

### Undecided
- Photo storage: Docker volume (decided). Only the path goes in the DB. Confine saving and getting to one file in `infra` (reason: even if replaced with MinIO or S3 later, `domain` does not need to change)
- Photo delivery: the API returns it via `GET /photos/{id}` (reason: consolidate authorization in the API. Viewing is for logged-in users only)
- Constraints: the volume needs backup separately from the DB. It cannot be shared if there are multiple servers (acceptable for a portfolio)

### Decision: introduce JWT refresh
- The access token (JWT) is short-lived (15 minutes, tentative), and the refresh token is long-lived (30 days, tentative)
- Reason: even if the JWT is stolen, the damage period is short, and the refresh token can be invalidated on the server side (revoked at logout)
- Store the refresh token in the DB as a hash (reason: so that it cannot be used as-is even if the DB leaks)
- Issue a new refresh token at every refresh and invalidate the old one (reason: prevent reuse of a stolen token)
- The table (`refresh_tokens`) is designed in the "Tables" section

## Tables
todos: write in a notebook and think

- What to do about tables?
  - Post table,
    - What about posts to this?
  - all users: id, user name
  - User table, the main id and follower id

### Table design (tentative)
Answer to the memo above: a post to a post is represented by `posts.parent_id` (self-reference). Reason: a thread has the same shape as a post, and no extra table is needed.

#### users
| Column | Type | Constraints / notes |
|---|---|---|
| id | UUID | PK |
| google_sub | string | UNIQUE, NOT NULL. Google's immutable ID (reason: email can change) |
| display_name | string | NOT NULL |
| bio | string | Nullable |
| avatar_photo_id | UUID | FK photos.id, nullable |
| created_at | datetime | NOT NULL |

#### photos
| Column | Type | Constraints / notes |
|---|---|---|
| id | UUID | PK |
| owner_id | UUID | FK users.id, NOT NULL |
| storage_path | string | NOT NULL. Relative path in the volume (reason: an absolute path breaks when the environment changes) |
| content_type | string | NOT NULL. Used for the Content-Type when serving |
| created_at | datetime | NOT NULL |

#### posts
| Column | Type | Constraints / notes |
|---|---|---|
| id | UUID | PK |
| author_id | UUID | FK users.id, NOT NULL |
| body | string | NOT NULL |
| photo_id | UUID | FK photos.id, nullable (photo is optional, one) |
| parent_id | UUID | FK posts.id, nullable. NULL means a normal post, a value means a reply |
| created_at | datetime | NOT NULL. Starting point of the 24-hour deletion check |
| deleted_at | datetime | Nullable. Logical deletion (reason: do not break the parent-child relation of replies) |

- The timeline shows only `parent_id IS NULL` (tentative. Replies are seen in the post detail)
- Indexes: `(author_id, created_at DESC)` (a user's post list), `(parent_id, created_at)` (reply list)

#### follows
| Column | Type | Constraints / notes |
|---|---|---|
| follower_id | UUID | FK users.id (the following side) |
| followee_id | UUID | FK users.id (the followed side) |
| created_at | datetime | NOT NULL |

- PK: `(follower_id, followee_id)` (reason: prevent double follow. Also fits the idempotency of `PUT`)
- CHECK: `follower_id <> followee_id` (cannot follow yourself)
- Index: `followee_id` (follower list)

#### reactions
| Column | Type | Constraints / notes |
|---|---|---|
| user_id | UUID | FK users.id |
| post_id | UUID | FK posts.id |
| created_at | datetime | NOT NULL |

- PK: `(user_id, post_id)` (reason: one per user per post)
- No kind column. The reaction is "like" only (decided. Reason: the requirement is only "add, remove" with no kind specified. Add a column when needed)

#### messages
| Column | Type | Constraints / notes |
|---|---|---|
| id | UUID | PK |
| sender_id | UUID | FK users.id, NOT NULL |
| recipient_id | UUID | FK users.id, NOT NULL |
| body | string | NOT NULL |
| created_at | datetime | NOT NULL. Starting point of the 24-hour deletion check |
| deleted_at | datetime | Nullable. Logical deletion |

- No conversation table. A conversation is derived from the `(sender_id, recipient_id)` pair (reason: one-to-one only, no approval, and no state to keep)
- Index: `(sender_id, recipient_id, created_at)`

#### refresh_tokens
| Column | Type | Constraints / notes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK users.id, NOT NULL |
| token_hash | string | UNIQUE, NOT NULL. SHA-256 hash. The raw value is not stored (reason: so that it cannot be used as-is even if the DB leaks) |
| expires_at | datetime | NOT NULL. 30 days from issue (`REFRESH_TOKEN_DAYS`) |
| revoked_at | datetime | Nullable. Set on refresh and logout (reason: so that reuse of a used token gets 401) |

- Create a new row at every refresh and set `revoked_at` on the row that was used
- No processing that revokes all of a user's tokens when reuse of a revoked token is detected (reason: narrow the scope for the portfolio)

#### Relations
- users 1 — N posts / photos / messages (sent and received)
- users N — N users (follows)
- users N — N posts (reactions)
- posts 1 — N posts (parent_id)
- users 1 — N refresh_tokens

#### Decisions
- User settings: do not create a separate table; add the needed items to users as columns. For now only `display_name`, `bio`, `avatar_photo_id` (reason: the requirements have no concrete settings items, and a separate table is excessive while items are few)
- DB product: PostgreSQL (`3techstack.md`)
- `users` and `photos` reference each other (`users.avatar_photo_id` → `photos.id`, `photos.owner_id` → `users.id`). The FK of `avatar_photo_id` is added after the tables are created (`use_alter`. Reason: circular reference)
- Store datetimes in UTC and always return them with a time zone when read. Saving a value without a time zone is rejected (reason: prevent drift in the 24-hour check)


## Asynchronous processing
Planned to be none

## Login, authentication and authorization flow

## Docker and containers
- Attach a photo volume to backend (`volumes` in `compose`). Make the mount destination a constant or environment variable and do not hard-code it

### Files to prepare
Dockerfile (backend, db)
compose.yaml
.dockerignore

### Containers
There are two containers: python (backend) and postgreSQL (db). To unify startup.

| Container | Contents | volume | Notes |
|---|---|---|---|
| db | PostgreSQL | For data | The init SQL also creates the test DB |
| backend | Python (API) | For photos | Start after `db` is up |

- Do not containerize frontend (Flutter). Reason: it is an iOS/Android app that runs on devices and emulators. The requirements have no Web, so running it in a container has little meaning
- The app connects to the started backend API over HTTPS

### Test DB
- Create a DB separate from production (e.g. `sns_test`). Reason: so that tests do not break production data
- Write the DB name, user, and password in `.env` (no hard-coding, excluded by `.gitignore`)

### Decisions
- Connection during development: pass the destination URL with `--dart-define`. The Android emulator uses `http://10.0.2.2:<port>` and the iOS simulator uses `http://localhost:<port>` (reason: on the Android emulator `localhost` points to the device itself and `10.0.2.2` points to the PC). On a real device, the PC's IP address
- HTTPS: HTTP is fine for local development. HTTPS is for production, which is out of scope since the portfolio is not run in production (reason: same as "Availability" in the non-functional requirements. The requirement "communication is HTTPS only" remains as a condition for when it is published)
- Note: both iOS and Android restrict HTTP communication by default. A setting that allows it only for development builds is needed (check the latest procedure when adopting)

## CI


Automated tests

Static analysis	Find writing mistakes without running	A variable with a misspelled name
Unit test	Check one part	Tax calculation is correct
Integration test	Connect parts and check	The calculated amount is saved in the order data
E2E test	Operate from start to end like a user	Can select a product and complete the purchase


Linter	Unused variables, bug-prone ways of writing	ESLint (JavaScript), Ruff (Python)
Type check	Errors such as passing a string where a number is expected	TypeScript (tsc), mypy (Python)
Formatter	Messy appearance such as indentation and line breaks	Prettier, ruff format
Security analysis	Ways of writing that may become vulnerabilities	CodeQL, Semgrep

Also consider checks based on CLAUDE.md

### Automated test design (tentative)
Run on GitHub Actions. It assumes the structure in `3techstack.md` (backend: Python+PostgreSQL, frontend: Flutter).

#### When to run
- Pushes to `develop` and `main`, and PRs to them
- Reason: since we do not push directly to `main` (CLAUDE.md), detect problems in the PR before merging

#### How to split jobs
Follows the memo above, "separate jobs for build and automated tests". Reason: the cause of failure (build or test) is immediately clear.

| job | Contents | Meaning of failure |
|---|---|---|
| build | `docker compose build` (db, backend) | The container cannot be built |
| backend-lint | `ruff check`, `ruff format --check`, `mypy` | Mistake in writing or types |
| backend-test | `pytest` (uses a PostgreSQL service container) | Mistake in behavior |
| frontend-lint | `flutter analyze`, `dart format --set-exit-if-changed` | Mistake in writing |
| frontend-test | `flutter test` | Mistake in behavior |
| security | CodeQL (backend Python only) | Ways of writing that may become vulnerabilities |

- Make lint and test separate jobs and run them in parallel (reason: shorten waiting time and separate the kinds of failure)
- Merging is not allowed unless all jobs pass (branch protection)

#### Handling by test type
| Type | Run in CI | Notes |
|---|---|---|
| Static analysis | Yes | Run in the lint jobs |
| Unit test | Yes | External services are replaced with fakes, so no network is needed |
| Integration test | Yes | backend-test connects to the DB. Reset the DB to its initial state for each test |
| E2E | No (tentative) | Narrow the scope for the portfolio. Aligned with `5how-to-code.md` |

#### Secrets
- Use test values only. Do not use the real Google secret or signing key
- Values needed by CI go in GitHub Secrets. Do not hard-code them in the workflow (prohibited in CLAUDE.md)

#### Checks based on CLAUDE.md (answer to the memo above)
Conclusion: automate only the conventions that can be expressed in tool settings. Do not automate the quality of design; check it in review.
Reason: "1 function 1 purpose" and "no God class" cannot be judged by machines, and forcing it would increase false positives.

| Convention | Automate | Method (candidates. Verify behavior when adopting) |
|---|---|---|
| No functions with 4 or more arguments | Yes | Ruff `PLR0913`, `lint.pylint.max-args = 3` |
| Numbers as constants | Yes | Ruff `PLR2004` (magic numbers) |
| Comment (docstring) on functions | Yes | Ruff `D103` etc. (presence only. The format of the content is not checked) |
| Dependency rule (`api` → `services` → `domain` ← `infra`) | Yes | Write a test that inspects imports (decide together with the dependency rule in `4detail-design.md`) |
| No nested if or complex match | Partly | Ruff `SIM102` etc. Missed cases are acceptable |
| No Japanese in function or variable names | No | Review. Japanese names are obvious as soon as they appear in code |
| 1 function 1 purpose, 1 class 1 purpose | No | Review |
| No dedicated functions for logging or error handling | No | Review |
| New code has tests | Partly | Detected indirectly by the coverage floor (below) |

- Write the settings in `backend/pyproject.toml` and run them in backend-lint
- For Flutter, only the standard rules of `flutter analyze` at first. Do not add convention-specific rules (reason: the setup effort is large and exceeds the portfolio scope)

#### Coverage floor
- backend: 80% (tentative). Run `pytest --cov --cov-fail-under=80` in backend-test
- Reason: the policy is to write tests for all code (quality in `1requirements.md`), so set a floor to detect forgotten tests. Not 100% because some parts, such as startup code, have low test value
- frontend: no floor. Reason: `flutter test --coverage` has no standard feature to fail on a floor. Decide after measuring
- Look at the actual values and raise it if it is not unreasonable

#### Decision: security scanning is CodeQL
- Reason: official support in GitHub Actions makes it easy to adopt. Fits the policy of narrowing the portfolio scope (Semgrep is skipped because it needs rule selection)
- Target is backend (Python) only. frontend (Dart) is out of scope (reason: assumed not included in CodeQL's supported languages. Check the latest support status when adopting)




## Test design, strategy??

# API design

Post API
Timeline viewing API
User viewing API


- API design too

## Assumptions (tentative)
- Authentication: verify the Google ID Token and issue our own JWT. After that, authenticate with `Authorization: Bearer` (reason: avoid cookie handling on mobile (iOS/Android))
- Viewing is for logged-in users only (requirement). Therefore everything except `POST /auth/google` and `POST /auth/refresh` requires authentication
- Lists use cursor-based pagination `?cursor=&limit=` (reason: does not shift when posts are added)
- No approval for DMs (tentative. If approval is introduced, add request and approve APIs)
- Path prefix is `/api/v1`

## Endpoints

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | /auth/google | Verify the Google ID Token and issue a JWT and refresh token |
| POST | /auth/refresh | Verify the refresh token and issue a new JWT and refresh token |
| POST | /auth/logout | Logout (revoke the refresh token) |

### User
| Method | Path | Description |
|---|---|---|
| GET | /users/me | My info |
| PATCH | /users/me | Update profile and settings |
| GET | /users/{user_id} | View a user |

### Posts and threads
| Method | Path | Description |
|---|---|---|
| POST | /posts | Create a post (text + optional photo. Specifying `parent_id` makes a reply = thread) |
| GET | /posts/{post_id} | Get a single post |
| DELETE | /posts/{post_id} | Delete a post (owner only, within 24 hours of posting) |
| GET | /posts/{post_id}/replies | List of replies |
| GET | /users/{user_id}/posts | A user's post list |
| GET | /timeline | Timeline (posts of followed users) |

### Photos
| Method | Path | Description |
|---|---|---|
| POST | /photos | Upload a photo. Specify the returned ID when creating a post (reason: separate sending the text and the image) |
| GET | /photos/{photo_id} | Get a photo (authentication required. Reason: the storage is a volume, so the API returns it) |

### Follow
| Method | Path | Description |
|---|---|---|
| PUT | /users/{user_id}/follow | Follow (idempotent) |
| DELETE | /users/{user_id}/follow | Unfollow |
| GET | /users/{user_id}/following | Following list |
| GET | /users/{user_id}/followers | Followers list |

### Reaction
| Method | Path | Description |
|---|---|---|
| PUT | /posts/{post_id}/reaction | Add a reaction (idempotent. One per user per post) |
| DELETE | /posts/{post_id}/reaction | Remove the reaction |

### Messages (DM)
| Method | Path | Description |
|---|---|---|
| GET | /conversations | Conversation list (DM screen) |
| GET | /conversations/{user_id}/messages | History with the other party |
| POST | /conversations/{user_id}/messages | Send |
| DELETE | /messages/{message_id} | Delete (sender only, within 24 hours of sending) |

## Error codes (decided)
| Status | Meaning | `error.code` |
|---|---|---|
| 401 | Not logged in, invalid token, expired | `unauthorized` |
| 403 | No permission (deleting another user's post or DM, etc.) | `forbidden` |
| 404 | Does not exist (including deleted) | `not_found` |
| 409 | Deletion after 24 hours | `deletion_expired` |
| 422 | Invalid input (empty text, following yourself, wrong photo format or size) | `invalid_input` |

- Exceeding 24 hours is 409. Reason: the request is written correctly and is rejected because of the state of the post (elapsed time). 422 is limited to errors in the input itself
- The error body is common to all APIs: `{"error": {"code": "...", "message": "..."}}`. Reason: the app can branch on `code`, and `message` is separated for display
- Corresponds one-to-one to the `domain` exceptions (NotFound / Forbidden / Expired / Invalid) (`4detail-design.md`)

## Request/response types (decided)
Common: IDs are UUID strings, datetimes are UTC ISO 8601 strings (reason: do not depend on the device time zone). Field names are snake_case. `?` means optional.

| Name | Fields |
|---|---|
| TokenPair | `access_token`, `refresh_token` |
| User | `id`, `display_name`, `bio?`, `avatar_photo_id?`, `created_at` |
| Post | `id`, `author: User`, `body`, `photo_id?`, `parent_id?`, `reaction_count`, `my_reaction: bool`, `created_at` |
| Message | `id`, `sender_id`, `recipient_id`, `body`, `created_at` |
| Conversation | `peer: User`, `last_message: Message` |
| Page\<T\> | `items: T[]`, `next_cursor?` (`null` means the last) |

| API | Request | Response |
|---|---|---|
| POST /auth/google | `id_token` | TokenPair |
| POST /auth/refresh | `refresh_token` | TokenPair |
| POST /auth/logout | `refresh_token` | 204 |
| PATCH /users/me | `display_name?`, `bio?`, `avatar_photo_id?` | User |
| POST /photos | `file` in multipart | `photo_id` |
| POST /posts | `body`, `photo_id?`, `parent_id?` | Post |
| PUT /posts/{id}/reaction | none | 204 |
| POST /conversations/{user_id}/messages | `body` | Message |
| GET (list) | `?cursor=&limit=` | Page\<…\> |
| DELETE, PUT (follow) | none | 204 |

- Deleted posts and messages are not returned (404)
- Reason for including `my_reaction`: the app can tell whether the user has reacted just from the timeline display, with no extra API call
- The upper limit of `limit` is 20 (constant. The requirement in "Performance"). Larger values are treated as 20

## Photo limits (tentative)
- Format: JPEG, PNG (reason: common in device cameras and galleries, and easy to validate)
- Size: up to 5MB. Make it a constant (`config.py`). Exceeding it is 422
- Validate by the contents (leading bytes), not the extension (reason: extensions can be faked)
- One photo per post (matches the table design)

## Decided in implementation (API)
Contents decided during implementation (backend 0 to 9). If they differ from the specification above, this section is authoritative.

### Common
- Creation returns 201 (`POST /posts`, `POST /photos`, `POST /conversations/{user_id}/messages`). Deletion, `PUT`, and `POST /auth/logout` return 204
- Type and required-field errors (FastAPI validation errors) also use the common body of 422 `invalid_input`. A domain exception not in the table gives 500 `internal_error`
- The API passes the current time as `now`. It is used for both the JWT expiry check and the 24-hour check (reason: to reproduce boundaries in tests)
- For text (post, DM, display name), strip leading and trailing whitespace before judging emptiness and length

### Limits (constants. Tentative)
| Item | Limit | Constant |
|---|---|---|
| Display name | 50 characters | `DISPLAY_NAME_MAX_LENGTH` |
| Bio | 300 characters | `BIO_MAX_LENGTH` |
| Post body | 500 characters | `POST_BODY_MAX_LENGTH` |
| DM body | 1000 characters | `MESSAGE_MAX_LENGTH` |
Reason: prevent oversized input. Exceeding it gives 422

### User
- `PATCH /users/me`: update only the given fields. To clear the bio, send an empty string (`null` means "no change")
- `avatar_photo_id`: only your own photo can be specified (another user's photo gives 403, a nonexistent one gives 404). Removing the avatar is not supported yet
- Do not include `google_sub` in responses (reason: do not show Google's identifier to others)

### Photos
- Determine the format by the contents (leading bytes), not by the declared Content-Type or the extension. The extension at save time and the Content-Type at delivery time also use the result
- Only your own photo can be attached to a post or used as an avatar (another user's photo gives 403, a nonexistent one gives 404)
- On upload, read at most the limit + 1 byte (reason: do not load a huge file into memory as a whole)
- The storage directory is the environment variable `PHOTO_DIR`. Escaping outside the storage directory with `../` is rejected (422)

### Posts, threads, reactions
- Specifying `parent_id` makes a reply (a reply to a reply is also allowed). If the parent does not exist or is deleted, 404
- `GET /users/{id}/posts` does not include replies (same handling as the timeline)
- Order and cursor of lists: posts, follows, and DM history are newest first, and `cursor` means older than it. Only the reply list is oldest first, and `cursor` means newer than it
- The cursor is `created_at`. If several items have the same time, some may be missed at a page boundary (acceptable. Reason: narrow the scope for the portfolio)
- The `Post` response includes `reaction_count` and `my_reaction`
- Reactions: cannot be added to deleted or nonexistent posts (404). Removing is idempotent and does not check whether the post exists

### Follow and timeline
- The following and followers lists are newest first by follow time
- Following yourself gives 422. It is also rejected by the DB CHECK constraint (double defense)
- The timeline contains only posts of followed users (not including your own posts, replies, or deleted posts). If you follow nobody, it is empty

### DM
- Sending to yourself gives 422. If the recipient does not exist, 404
- Only the sender can delete (the recipient gets 403)
- History is fetched only between you and the other party. Even if a third party specifies the same party, the list is empty
- The conversation list is not paginated (it returns the latest one per party, newest first). The implementation reads all messages involving the user and narrows them down, so it gets slower as the count grows (acceptable. Reason: narrow the scope for the portfolio)

## Undecided (write later)
- Kinds of reactions (same as "Undecided" in the Tables section). Until decided, `reaction` has no kind (like only)

# Flutter (frontend) design (tentative)
Policy: the app handles only display and input, and rules such as permissions and 24 hours are decided by the API (reason: decisions on the app side can be tampered with. "Data flow" above).
Libraries are candidates. Check the latest support status when adopting.

## Screens and transitions
| Screen | API used | Transitions to |
|---|---|---|
| Login | POST /auth/google | Timeline |
| Timeline | GET /timeline, PUT/DELETE reaction | Post detail, create post, profile |
| Create post (replies use the same screen) | POST /photos, POST /posts | Back |
| Post detail (thread) | GET /posts/{id}, GET replies, DELETE | Create post (reply), profile |
| Profile | GET /users/{id}, /users/{id}/posts, follow APIs | Follow lists, DM, settings (own only) |
| Following / followers list | GET following / followers | Profile |
| Settings | GET/PATCH /users/me, POST /auth/logout | Login (on logout) |
| DM list | GET /conversations | DM (conversation) |
| DM (conversation) | GET/POST messages, DELETE message | None |

- The bottom tabs are three: "Timeline, DM list, Profile (own)" (reason: quick access to the high-priority features)
- The search page is out of scope (scope). When not logged in, show only the login screen (viewing is for logged-in users only)

## Directory structure
```
frontend/lib/
  core/          # API client, token storage, error types, constants (24 hours etc. only use the API's value for display)
  features/
    auth/ users/ posts/ follows/ messages/
      data/          # API client calls, repository implementations, response type conversion
      domain/        # Models used by screens, repository interfaces
      presentation/  # Screens, widgets, state management (Notifier)
  app.dart       # Routing, assembling dependencies at startup
  main.dart      # Startup only
frontend/test/   # Same structure as lib
```
- Reason: splitting by feature lets us build in the same order as backend features (authentication → user → post …) and keeps changes within one feature
- Photos, reactions, and threads are included in `posts/` (because the API boundary is under `/posts`)

## Dependency rule
```
presentation → domain ← data
```
- Screens (presentation) do not call the API client directly and use it via repositories in `domain`
- `data` implements the interfaces of `domain` and is assembled in `app.dart`
- Reason: the API can be replaced with a fake in tests. The direction matches the backend dependency rule, so it can be read with the same idea

## State management
- Riverpod (candidate). One Notifier per screen
- Reason: dependencies are easy to swap in tests. Do not use code generation (metaprogramming) (CLAUDE.md. Consult if it is to be used)
- Lists (timeline, replies, DM) hold `next_cursor` and fetch the next page when scrolled to the end (matches the cursor style in the API design)
- Screen state is one of three: loading, success, failure

## Authentication and tokens
- Google login: get the ID Token with `google_sign_in` (candidate) and send it to `POST /auth/google`
- Storage: keep the JWT and refresh token in `flutter_secure_storage` (candidate). Reason: it can be stored in a secure area of the device and is less likely to leak than plain files or SharedPreferences
- Attaching: add `Authorization: Bearer` in the common handling of the API client (do not write it on each screen)
- On a 401, run `POST /auth/refresh` once with the refresh token and retry the original request
- If the refresh also gets 401, delete the tokens and return to the login screen
- Even if multiple 401s arrive at the same time, merge the refresh into one (reason: the refresh token is replaced at every refresh and the old one becomes invalid. "JWT refresh" above)

## Error display
| API | App behavior |
|---|---|
| 401 (refresh also failed) | Go to the login screen |
| 403 | Show "No permission" |
| 404 | Show "Not found" and remove it from the list |
| 409 | Show "The time allowed for deletion has passed" (hide the delete button, but treat the API result as the authority) |
| 422 | Show `error.message` near the input field |
| Network error | Show a retry button |

- The delete button visibility check uses `created_at` only for appearance. The API does the rejecting

## Connection destination and settings
- Pass the API URL by build-time settings (such as `--dart-define`). Do not hard-code it ("Things forbidden to hard-code")
- Do not put Google's client secret in the app (reason: anything in the app can be extracted. ID Token verification is on the API side)
- For the emulator → backend connection during development, see "Decisions" above (Containers section)

## Tests
| Type | Target | Method |
|---|---|---|
| Unit | Repositories, Notifiers, token refresh | Replace the API client with a fake |
| Widget | Screen display, input, error display | `flutter test`. Write both success and failure |
| E2E | No (tentative. Aligned with `5how-to-code.md`) | |

- Checking on real devices and emulators is manual (reason: narrow the CI scope)

## Decisions
- State management: Riverpod, routing: go_router, HTTP client: dio (listed in `3techstack.md`). Reason: widely used in Flutter, with plenty of information

## Undecided
- How to select a photo (camera, gallery) and downscaling before upload
- Screen design (colors, components)

# Things forbidden to push to GitHub
Exclude with `.gitignore`. Write the values in `.env`.

- `.env`: the place where credentials are gathered. If leaked, a third party can operate
- Google OAuth client secret: if leaked, the app can be impersonated
- JWT signing key: if leaked, tokens can be forged
- DB password and connection string: if leaked, the DB can be accessed directly
- Uploaded photos, DB dumps: contain users' personal information
- `node_modules`, `__pycache__`, build artifacts: can be regenerated and are large

# Things forbidden to hard-code
Do not write them directly in code; use `.env` or constants.

- Secrets (the credentials, signing keys, and DB connection info above): if left in code, they also leak from history
- External URLs and port numbers: they change per environment
- Numbers such as 24 hours (deletable time, page limit, photo size limit): "Numbers as constants" in CLAUDE.md. Show the meaning by name and keep one place to change

# Environment variables
Write the values in `.env`. Put only the names in `backend/.env.example` (reason: share the needed variables without leaking the values).

| Variable | Contents |
|---|---|
| `DATABASE_URL` | Connection URL of the DB |
| `JWT_SECRET` | Signing key of the JWT |
| `GOOGLE_CLIENT_ID` | Client ID of Google OAuth (used to check `aud` of the ID Token) |
| `PHOTO_DIR` | Directory where photos are stored (the volume mount destination in Docker) |

- If any is not set, fail at startup (reason: do not start running with missing settings)
