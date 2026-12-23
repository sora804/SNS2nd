# How to develop

## Progress
- Decision: build backend first up to the last feature (DM), and build frontend together afterwards (reason: screens depend on the API types, so building after the API is fixed means less rework)
- backend: items 0 to 9 of the implementation order (foundation, authentication, user, post, photo, follow, thread, reaction, timeline, DM) are implemented. Unit tests and API integration tests pass
- frontend: there is code in `frontend/` (made separately from the backend implementation. Its progress and tests are unchecked. This development environment has no Flutter SDK, so it cannot be run)
- Unchecked or not yet created:
  - Verification on PostgreSQL (tests run on in-memory SQLite. Reason: so tests do not depend on a DB server)
  - `compose.yaml`, Dockerfile, CI (GitHub Actions)
  - Settings of `ruff` and `mypy` are in `backend/pyproject.toml`. Running them in CI is not set up


## How to proceed with TDD
Run the following cycle for each feature.

1. Red: Write a failing test first. Run it and confirm it fails (reason: confirm the test can really detect the problem)
2. Green: Write the minimum code that makes the test pass
3. Refactor: With the tests still passing, tidy up following the conventions in CLAUDE.md
4. Move on to the next test

### Granularity of one cycle
- 1 test = 1 behavior. This matches 1 function = 1 purpose (CLAUDE.md)
- Always write both a success case and a failure case (CLAUDE.md)
- It is fine to write the failure case first. Example: deleting after 24 hours is rejected

### What to use
- backend: pytest, Ruff (linter/formatter), mypy (type check)
- frontend: `flutter test`, `flutter analyze` (`3techstack.md` says Flutter)
- Run them with the `run-alltests` skill. Pass all tests before committing

### Types of tests
| Type | Target | When to use |
|---|---|---|
| Unit | One function or class | Required for all code (quality in `1requirements.md`) |
| Integration | API + DB | Per endpoint, three kinds: success, authorization error, nonexistent ID. Placed in `api/routers/*_test.py` (in-memory SQLite, only Google is a fake) |
| E2E | A series of operations from the screen | Out of scope (tentative. Narrowing scope because this is a portfolio) |

## Implementation order
Follow the priority in `1requirements.md`. Do not change the order, because earlier layers are prerequisites for later ones.

| Order | Feature | Test to write first (Red) |
|---|---|---|
| 1 | Authentication | A JWT is issued for a valid Google ID Token / an invalid or expired token gets 401 |
| 2 | User | Can get own info / nonexistent ID gets 404 / cannot update another user's profile |
| 3 | Post | Can create with text only / empty text is rejected / the author can delete within 24 hours / cannot delete after 24 hours or another user's post |
| 4 | Photo | Can upload an image and attach it to a post / wrong format or size is rejected |
| 5 | Follow | Can follow / double follow is idempotent / following yourself is rejected / can unfollow |
| 6 | Thread | Can reply by specifying `parent_id` / nonexistent parent gets 404 / can get the list of replies |
| 7 | Reaction | Can add / adding twice to the same post stays as one (idempotent) / can remove |
| 8 | Timeline | Only posts from followed users / replies do not appear / can get the next page with the cursor |
| 9 | DM | Can send / can get the conversation list / non-parties cannot view / cannot delete after 24 hours |

### Order of writing within each feature
1. Unit tests for domain rules (24-hour check, ban on self-follow, etc.) → implement
2. Unit tests for DB operations → implement
3. Integration tests for the API → implement the endpoint
4. frontend screens (`flutter test`)

Reason: fixing the rules first lets the API and screen implementations depend on those rules, so lower layers are less likely to break.

## Units to implement
Names are the class names in `4detail-design.md`. Run Red → Green → Refactor for each feature.

### backend
| Order | Feature | Units to implement |
|---|---|---|
| 0 | Foundation | `config.py`, DomainError, DB connection and test DB initialization |
| 1 | Authentication | GoogleTokenVerifier (tested with a fake) → JwtIssuer → AuthService |
| 2 | User | UserRepository → UserService |
| 3 | Post | DeletionPolicy → PostRepository → PostService |
| 4 | Photo | PhotoRules → PhotoStorage → PhotoService |
| 5 | Follow | FollowPolicy → FollowService |
| 6 | Thread | parent_id in PostService, list_replies |
| 7 | Reaction | ReactionService |
| 8 | Timeline | TimelineService |
| 9 | DM | Reuse DeletionPolicy → MessageService |

- Reason for putting the foundation at 0: all later features use it
- Reason for putting authentication first: all other APIs require authentication (priority 1 in `1requirements.md`)
- For each feature, confirm the dependency-rule check test passes before moving on

### frontend
Build after the matching backend API passes its integration tests (reason: screens depend on the API types).

| Order | Feature | Units to implement |
|---|---|---|
| 0 | Foundation | config, AppError, ApiClient, TokenStorage, TokenRefresher |
| 1 | Authentication | AuthRepository → login screen (including the move to the login screen on 401) |
| 2 | User | UserRepository → profile and settings screens |
| 3 | Post and photo | PostRepository → post creation screen |
| 4 | Follow | FollowRepository → following and followers lists |
| 5 | Thread, reaction, timeline | Post detail, timeline screen (fetch the next page with the cursor) |
| 6 | DM | MessageRepository → DM list and conversation screens |

- For each feature, go in this order: repository (unit test with a fake ApiClient) → Notifier → screen

## Conventions when writing tests
- Name test files `<name of the file under test>_test.py` and put them in the same directory as the file under test (CLAUDE.md)
- Name tests by the expected behavior. Example: `test_delete_post_rejects_after_24_hours`
- Do not use Japanese in names. Comments are in Japanese (CLAUDE.md)
- Make numbers such as 24 hours constants. Use the same constants in tests (reason: follow value changes)
- Do not make time depend on the current time; pass it as an argument (reason: the 24-hour boundary can be reproduced in tests)
- Replace external services (Google authentication) with fakes in tests. Do not call the real ones
- Reset the DB to its initial state for each test (reason: avoid tests affecting each other)

## Checks before commit
- `ruff check` / `ruff format --check` pass
- `mypy` passes
- All tests pass
- New or changed code has tests
- No secrets are included ("Things forbidden to push to GitHub" in `2system-design.md`)

## Decisions
- E2E: not included ("Types of tests" above)
- When a reaction is added twice: do nothing (idempotent. `2system-design.md`)
- Coverage: 80% for backend, decide for frontend after measuring (CI section of `2system-design.md`)
