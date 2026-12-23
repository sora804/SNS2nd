from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.config import BIO_MAX_LENGTH, DISPLAY_NAME_MAX_LENGTH
from app.domain.entities import Photo, User
from app.domain.errors import ForbiddenError, InvalidError, NotFoundError
from app.services.fakes import InMemoryPhotoRepository, InMemoryUserRepository
from app.services.user_service import ProfileInput, UserService

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def make_user(name: str = "Taro", bio: str | None = "hi") -> User:
    """
    テスト用のユーザーを作る
    @param name: str 表示名
    @param bio: str | None 自己紹介
    @return User: ユーザー
    """

    return User(id=uuid4(), google_sub=f"sub-{uuid4()}", display_name=name, created_at=NOW, bio=bio)


def build(
    *users: User, photos: InMemoryPhotoRepository | None = None
) -> tuple[UserService, InMemoryUserRepository]:
    """
    ユーザーを入れた保存先とサービスを作る
    @param users: User 最初から保存しておくユーザー
    @param photos: InMemoryPhotoRepository | None 写真の情報の保存先(省略すると空)
    @return tuple: サービスと保存先
    """

    repository = InMemoryUserRepository()
    repository.users.extend(users)
    return UserService(repository, photos or InMemoryPhotoRepository()), repository


def test_get_user_returns_user() -> None:
    """
    存在するユーザーを取得できる
    @param なし
    @return None
    """

    user = make_user()
    service, _ = build(user)

    assert service.get_user(user.id) == user


def test_get_user_raises_not_found() -> None:
    """
    存在しないIDは NotFoundError
    @param なし
    @return None
    """

    service, _ = build()

    with pytest.raises(NotFoundError):
        service.get_user(uuid4())


def test_update_profile_changes_only_given_fields() -> None:
    """
    指定した項目だけ変わり、None の項目は元のまま
    @param なし
    @return None
    """

    user = make_user()
    service, repository = build(user)

    updated = service.update_profile(user.id, ProfileInput(display_name="Jiro"))

    assert (updated.display_name, updated.bio) == ("Jiro", "hi")
    assert repository.users[0] == updated


def test_update_profile_can_clear_bio_with_empty_string() -> None:
    """
    自己紹介は空文字で消せる
    @param なし
    @return None
    """

    user = make_user()
    service, _ = build(user)

    assert service.update_profile(user.id, ProfileInput(bio="")).bio == ""


def test_update_profile_accepts_max_length_boundary() -> None:
    """
    上限ちょうどの長さは受け付ける(境界)
    @param なし
    @return None
    """

    user = make_user()
    service, _ = build(user)

    profile = ProfileInput(display_name="a" * DISPLAY_NAME_MAX_LENGTH, bio="b" * BIO_MAX_LENGTH)

    assert service.update_profile(user.id, profile).bio == "b" * BIO_MAX_LENGTH


@pytest.mark.parametrize(
    "profile",
    [
        ProfileInput(display_name=""),
        ProfileInput(display_name="   "),
        ProfileInput(display_name="a" * (DISPLAY_NAME_MAX_LENGTH + 1)),
        ProfileInput(bio="b" * (BIO_MAX_LENGTH + 1)),
    ],
)
def test_update_profile_rejects_invalid_input_without_saving(profile: ProfileInput) -> None:
    """
    不正な入力は InvalidError で、保存されない
    @param profile: ProfileInput 不正な更新内容
    @return None
    """

    user = make_user()
    service, repository = build(user)

    with pytest.raises(InvalidError):
        service.update_profile(user.id, profile)

    assert repository.users[0] == user


def test_update_profile_raises_not_found_for_unknown_user() -> None:
    """
    存在しないユーザーの更新は NotFoundError
    @param なし
    @return None
    """

    service, _ = build()

    with pytest.raises(NotFoundError):
        service.update_profile(uuid4(), ProfileInput(display_name="x"))


def test_update_profile_does_not_touch_other_users() -> None:
    """
    他のユーザーの内容は変わらない
    @param なし
    @return None
    """

    me, other = make_user("Me"), make_user("Other")
    service, repository = build(me, other)

    service.update_profile(me.id, ProfileInput(display_name="New"))

    assert repository.users[1] == other


def test_update_profile_sets_own_photo_as_avatar() -> None:
    """
    自分の写真をアイコンにできる
    @param なし
    @return None
    """

    user = make_user()
    photos = InMemoryPhotoRepository()
    photo = Photo(uuid4(), user.id, "a.jpg", "image/jpeg", NOW)
    photos.add(photo)
    service, _ = build(user, photos=photos)

    updated = service.update_profile(user.id, ProfileInput(avatar_photo_id=photo.id))

    assert updated.avatar_photo_id == photo.id


def test_update_profile_rejects_unknown_and_other_users_avatar() -> None:
    """
    存在しない写真は NotFoundError、他人の写真は ForbiddenError で、保存されない
    @param なし
    @return None
    """

    user = make_user()
    photos = InMemoryPhotoRepository()
    others = Photo(uuid4(), uuid4(), "a.jpg", "image/jpeg", NOW)
    photos.add(others)
    service, repository = build(user, photos=photos)

    with pytest.raises(NotFoundError):
        service.update_profile(user.id, ProfileInput(avatar_photo_id=uuid4()))
    with pytest.raises(ForbiddenError):
        service.update_profile(user.id, ProfileInput(avatar_photo_id=others.id))

    assert repository.users[0].avatar_photo_id is None
