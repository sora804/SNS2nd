from dataclasses import dataclass

from app.services.auth_service import AuthService
from app.services.follow_service import FollowService
from app.services.message_service import MessageService
from app.services.photo_service import PhotoService
from app.services.post_service import PostService
from app.services.reaction_service import ReactionService
from app.services.timeline_service import TimelineService
from app.services.user_service import UserService


@dataclass(frozen=True)
class ServiceSet:
    """1リクエストで使うサービスの一式(同じDBセッションで組み立てる)"""

    auth: AuthService
    users: UserService
    posts: PostService
    photos: PhotoService
    follows: FollowService
    reactions: ReactionService
    timeline: TimelineService
    messages: MessageService
