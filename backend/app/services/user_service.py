from dataclasses import dataclass, replace
from uuid import UUID

from app.config import BIO_MAX_LENGTH, DISPLAY_NAME_MAX_LENGTH
from app.domain.entities import User
from app.domain.errors import ForbiddenError, InvalidError, NotFoundError
from app.domain.interfaces import PhotoRepository, UserRepository


@dataclass(frozen=True)
class ProfileInput:
    """プロフィール更新の入力。None の項目は変更しない(自己紹介を消すときは空文字)"""

    display_name: str | None = None
    bio: str | None = None
    avatar_photo_id: UUID | None = None


class UserService:
    """ユーザーの取得とプロフィール更新を扱う"""

    def __init__(self, users: UserRepository, photos: PhotoRepository) -> None:
        """
        @param users: UserRepository ユーザーの保存先
        @param photos: PhotoRepository 写真の情報の保存先(アイコンの確認に使う)
        @return None
        """

        self._users = users
        self._photos = photos

    def get_user(self, user_id: UUID) -> User:
        """
        ユーザーを取得する
        @param user_id: UUID 取得するユーザーのID
        @return User: ユーザー。存在しなければ NotFoundError
        """

        user = self._users.find_by_id(user_id)
        if user is None:
            raise NotFoundError("ユーザーが存在しない")
        return user

    def update_profile(self, user_id: UUID, profile: ProfileInput) -> User:
        """
        自分のプロフィールを更新する(指定された項目だけ変える)
        @param user_id: UUID 更新するユーザー自身のID(JWTから取り出した値)
        @param profile: ProfileInput 更新内容
        @return User: 更新後のユーザー。不在なら NotFoundError、不正なら InvalidError、
            他人の写真なら ForbiddenError
        """

        # 存在確認と入力の検証を、保存の前に済ませる
        user = self.get_user(user_id)
        self._validate(profile)
        self._ensure_avatar_usable(profile.avatar_photo_id, user_id)

        # 指定された項目だけ置き換えて保存する
        new_name = user.display_name if profile.display_name is None else profile.display_name
        new_bio = user.bio if profile.bio is None else profile.bio
        new_avatar = (
            user.avatar_photo_id if profile.avatar_photo_id is None else profile.avatar_photo_id
        )
        updated = replace(user, display_name=new_name, bio=new_bio, avatar_photo_id=new_avatar)
        self._users.update(updated)
        return updated

    @staticmethod
    def _validate(profile: ProfileInput) -> None:
        """
        プロフィールの入力規則を確認する
        @param profile: ProfileInput 更新内容
        @return None: 違反なら InvalidError
        """

        name = profile.display_name
        if name is not None and not name.strip():
            raise InvalidError("表示名が空")
        if name is not None and len(name) > DISPLAY_NAME_MAX_LENGTH:
            raise InvalidError("表示名が長すぎる")
        if profile.bio is not None and len(profile.bio) > BIO_MAX_LENGTH:
            raise InvalidError("自己紹介が長すぎる")

    def _ensure_avatar_usable(self, photo_id: UUID | None, user_id: UUID) -> None:
        """
        アイコンにする写真が存在し、本人のものか確認する
        @param photo_id: UUID | None アイコンにする写真のID(無ければ何もしない)
        @param user_id: UUID 更新するユーザー自身のID
        @return None: 写真が無ければ NotFoundError、他人のものなら ForbiddenError
        """

        if photo_id is None:
            return
        photo = self._photos.find_by_id(photo_id)
        if photo is None:
            raise NotFoundError("写真が存在しない")
        if photo.owner_id != user_id:
            raise ForbiddenError("他人の写真はアイコンにできない")
