# Requirements

## Current problem (what to solve)

- To win SNS development projects, there is no deliverable that shows production-level development skill
  - What to show: authentication, follow, posts, threads, DM, tests, design documents
- (Problem as a service) Gain knowledge
- (Problem as a service) Talk with people (chat, DM)

## Needs

- Users can follow each other
- Users can create a post made of text and an optional photo
- Users can send messages
- Users can log in with a Google account
- Users can reply to a post (thread) and react to it
- Users can see the posts of the people they follow on a timeline
- Posts and messages can be deleted within 24 hours

## Functional requirements

- Google authentication login
  - Logout
- User
  - View and edit profile
  - Change settings
- Follow
  - Follow, unfollow
  - Lists of following and followers
- Post (camera and photo buttons)
  - Post text + optional photo
- Reaction to a post
  - Add, remove (one per user per post)
- Post to a post (thread)
  - Reply, list of replies
- Timeline
  - Show posts of followed users
- Message feature from a user to another user
  - Send, conversation list, show history
  - Approval-based??
    - Tentative: no approval (aligned with the API design in `2system-design.md`)
- What about notifications?
  - Out of scope (scope in `2system-design.md`)

### Deleting posts and DMs
- Possible only within 24 hours
- Posts only by the author, DMs only by the sender. The 24 hours start from the post or send time

### Block and report
- Out of scope (scope in `2system-design.md`)

### Search
- Out of scope (scope in `2system-design.md`)

## Non-functional requirements

- Encryption around login??
  - Communication is HTTPS only
  - JWT is signed and has an expiry
  - No passwords are held (because of Google authentication)
- Message (DM) encryption
  - Communication is HTTPS
  - Encryption at rest in the DB and E2E encryption are out of scope (reason: narrow the scope because this is a portfolio)
- Secrets go in `.env` (details: "Things forbidden to push to GitHub" in `2system-design.md`)

### Who can view
Logged-in users only
- DMs can be viewed only by the two parties
- Only the owner can delete

### Performance
Tentative values (to be adjusted)
- Timeline retrieval within 1 second
- One list request returns at most 20 items

### Availability
Out of scope (reason: this is a portfolio and will not be run in production)

### Quality
- Write unit tests for all code (both success and failure cases)

### Photos
- Storage: Docker volume (`2system-design.md`)
- Format: JPEG and PNG, size limit: 5MB (tentative. See "Photo limits" in `2system-design.md`)

### Supported devices
iOS, android

## Priority
1. Authentication
2. Follow, posts
3. Threads, reactions, timeline
4. Messages (DM)

Reason: follow the order of "authentication, follow, posts, threads, DM" in the problem statement (above), and build first what other features depend on
