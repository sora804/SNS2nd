# How to develop

## Progress
- Decision: build the backend first, all the way to the last feature (DM), and build the frontend together afterwards. Reason: screens depend on the API types, so building them once the API is settled means less rework
- Backend: items 0 to 9 of the implementation order (foundation, authentication, user, post, photo, follow, thread, reaction, timeline, DM) are implemented. The unit tests and API integration tests pass
- Frontend: there is code in `frontend/`. It was written separately from the backend work, and its progress and tests have not been checked. This development environment has no Flutter SDK, so the code cannot be run here
- Not yet checked or not yet created:
  - Verification on PostgreSQL (the tests run on in-memory SQLite, so that they do not depend on a DB server)
  - `compose.yaml`, the Dockerfile, and CI (GitHub Actions)
  - The `ruff` and `mypy` settings are in `backend/pyproject.toml`, but running them in CI is not set up


## How to do TDD
Repeat the following cycle for each feature.

1. Red: Write a failing test first, run it, and confirm that it fails. Reason: this shows that the test can really detect the problem
2. Green: Write the minimum code that makes the test pass
3. Refactor: Keeping the tests green, clean up the code according to the conventions in CLAUDE.md
4. Move on to the next test

### Size of one cycle
- One test checks one behavior, just as one function has one purpose (CLAUDE.md)
- Always write both a success case and a failure case (CLAUDE.md)
- You may write the failure case first. Example: deleting after 24 hours is rejected

### Tools
- Backend: pytest, Ruff (linter and formatter), mypy (type checker)
- Frontend: `flutter test` and `flutter analyze` (the frontend is Flutter, as `3techstack.md` says)
- Run them with the `run-alltests` skill. All tests must pass before you commit

### Kinds of tests
| Kind | What it covers | When to use it |
|---|---|---|
| Unit | One function or class | Required for all code (quality in `1requirements.md`) |
| Integration | API + DB | For each endpoint, three cases: success, authorization error, nonexistent ID. Placed in `api/routers/*_test.py` (in-memory SQLite; only Google is a fake) |
| E2E | A full flow of operations from the screen | Out of scope (tentative; I keep the scope small because this is a portfolio) |

## Implementation order
Follow the priority in `1requirements.md`. Do not change the order, because each feature depends on the ones before it.

| Order | Feature | Test to write first (Red) |
|---|---|---|
| 1 | Authentication | A valid Google ID Token gives a JWT / an invalid or expired token gets 401 |
| 2 | User | You can get your own info / a nonexistent ID gets 404 / you cannot update another user's profile |
| 3 | Post | You can post with text only / empty text is rejected / the author can delete within 24 hours / deleting after 24 hours, or deleting another user's post, is rejected |
| 4 | Photo | You can upload an image and attach it to a post / a wrong format or size is rejected |
| 5 | Follow | You can follow / following twice has no extra effect (idempotent) / following yourself is rejected / you can unfollow |
| 6 | Thread | You can reply by giving `parent_id` / a nonexistent parent gets 404 / you can get the list of replies |
| 7 | Reaction | You can add one / adding twice to the same post still leaves one (idempotent) / you can remove it |
| 8 | Timeline | Only posts from followed users appear / replies do not appear / the cursor gives the next page |
| 9 | DM | You can send / you can get the conversation list / people outside the conversation cannot view it / deleting after 24 hours is rejected |

### Order of work within each feature
1. Unit tests for the domain rules (the 24-hour check, the ban on following yourself, and so on), then the implementation
2. Unit tests for the DB operations, then the implementation
3. Integration tests for the API, then the endpoint
4. Frontend screens (`flutter test`)

Reason: if the rules are fixed first, the API and the screens can rely on them, and the lower layers are less likely to break later.

## Units to implement
The names are the class names in `4detail-design.md`. Run Red, Green, Refactor for each feature.

### Backend
| Order | Feature | Units to implement |
|---|---|---|
| 0 | Foundation | `config.py`, DomainError, DB connection and test DB setup |
| 1 | Authentication | GoogleTokenVerifier (tested with a fake) → JwtIssuer → AuthService |
| 2 | User | UserRepository → UserService |
| 3 | Post | DeletionPolicy → PostRepository → PostService |
| 4 | Photo | PhotoRules → PhotoStorage → PhotoService |
| 5 | Follow | FollowPolicy → FollowService |
| 6 | Thread | `parent_id` in PostService, `list_replies` |
| 7 | Reaction | ReactionService |
| 8 | Timeline | TimelineService |
| 9 | DM | Reuse DeletionPolicy → MessageService |

- The foundation is number 0 because every later feature uses it
- Authentication comes first because every other API requires it (priority 1 in `1requirements.md`)
- For each feature, check that the dependency-rule test passes before moving on

### Frontend
Build a feature after its backend API passes the integration tests. Reason: screens depend on the API types.

| Order | Feature | Units to implement |
|---|---|---|
| 0 | Foundation | config, AppError, ApiClient, TokenStorage, TokenRefresher |
| 1 | Authentication | AuthRepository → login screen (including the redirect to the login screen on 401) |
| 2 | User | UserRepository → profile and settings screens |
| 3 | Post and photo | PostRepository → post creation screen |
| 4 | Follow | FollowRepository → following and followers lists |
| 5 | Thread, reaction, timeline | Post detail and timeline screens (the next page is fetched with the cursor) |
| 6 | DM | MessageRepository → DM list and conversation screens |

- For each feature, work in this order: repository (unit-tested with a fake ApiClient) → Notifier → screen

## Rules for writing tests
- Name a test file `<name of the file under test>_test.py` and put it in the same directory as the file under test (CLAUDE.md)
- Name each test after the behavior it expects. Example: `test_delete_post_rejects_after_24_hours`
- Do not use Japanese in names. Comments are written in Japanese (CLAUDE.md)
- Put numbers such as 24 hours in constants, and use the same constants in the tests. Reason: the tests then follow any change of the value
- Do not let tests depend on the real current time; pass the time in as an argument. Reason: this lets the tests reproduce the 24-hour boundary
- Replace external services (Google authentication) with fakes in tests. Never call the real ones
- Reset the DB to its initial state for every test. Reason: tests must not affect each other

## Checks before committing
- `ruff check` and `ruff format --check` pass
- `mypy` passes
- All tests pass
- New or changed code has tests
- No secrets are included (see "Things forbidden to push to GitHub" in `2system-design.md`)

## Decisions
- E2E: not included (see "Kinds of tests" above)
- When a reaction is added twice: do nothing (idempotent. See `2system-design.md`)
- Coverage: 80% for the backend; for the frontend, decide after measuring (see the CI section of `2system-design.md`)
