# Requirements

## Problem to solve

- To win SNS development jobs, I have no work sample that shows professional-level skill
  - What I want to show: authentication, follow, posts, threads, DM, tests, design documents
- (Problem the service solves) Gaining knowledge
- (Problem the service solves) Talking with people (chat, DM)

## Needs

- Users can follow other users
- Users can post text with an optional photo
- Users can send messages
- Users can log in with a Google account
- Users can reply to a post (thread) and react to it
- Users can see posts from the people they follow on a timeline
- Users can delete a post or message within 24 hours

## Functional requirements

- Login with Google authentication
  - Logout
- User
  - View and edit the profile
  - Change settings
- Follow
  - Follow and unfollow
  - Lists of following and followers
- Post (camera and photo buttons)
  - Post text with an optional photo
- Reaction to a post
  - Add and remove (one per user per post)
- Reply to a post (thread)
  - Reply, list replies
- Timeline
  - Show posts from the users I follow
- Messages from one user to another
  - Send, list conversations, show history
  - Require approval??
    - Tentative: no approval (matches the API design in `2system-design.md`)
- What about notifications?
  - Out of scope (see the scope in `2system-design.md`)

### Deleting posts and DMs
- Allowed only within 24 hours
- Only the author can delete a post, and only the sender can delete a DM. The 24 hours start when the post or message was created

### Block and report
- Out of scope (see the scope in `2system-design.md`)

### Search
- Out of scope (see the scope in `2system-design.md`)

## Non-functional requirements

- Encryption around login??
  - Communication is over HTTPS only
  - The JWT is signed and expires
  - No passwords are stored (login is through Google)
- Message (DM) encryption
  - Communication is over HTTPS
  - Encryption at rest in the DB and end-to-end encryption are out of scope (reason: this is a portfolio, so I keep the scope small)
- Secrets go in `.env` (details: "Things forbidden to push to GitHub" in `2system-design.md`)

### Who can view
Logged-in users only
- A DM can be viewed only by the two people in it
- Only the owner can delete

### Performance
Tentative values (to be adjusted)
- Getting the timeline takes at most 1 second
- One list request returns at most 20 items

### Availability
Out of scope (reason: this is a portfolio and will not run in production)

### Quality
- Write unit tests for all code (both success and failure cases)

### Photos
- Storage: a Docker volume (see `2system-design.md`)
- Format: JPEG and PNG. Size limit: 5MB (tentative. See "Photo limits" in `2system-design.md`)

### Supported devices
iOS and Android

## Priority
1. Authentication
2. Follow and posts
3. Threads, reactions, and timeline
4. Messages (DM)

Reason: this follows the order in the problem statement above ("authentication, follow, posts, threads, DM"), and the features that others depend on come first
