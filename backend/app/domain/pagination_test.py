from datetime import UTC, datetime, timedelta

from app.config import PAGE_LIMIT_MAX
from app.domain.pagination import PageQuery, build_page, fetch_page

BASE = datetime(2026, 1, 1, tzinfo=UTC)


def times(count: int) -> list[datetime]:
    """
    新しい順に並んだ日時を作る
    @param count: int 件数
    @return list[datetime]: 新しい順の日時
    """

    return [BASE - timedelta(minutes=i) for i in range(count)]


def test_build_page_without_remainder_has_no_next_cursor() -> None:
    """
    limit 以下なら全件を返し、next_cursor は None
    @param なし
    @return None
    """

    page = build_page(times(3), 3, lambda t: t)

    assert len(page.items) == 3
    assert page.next_cursor is None


def test_build_page_with_remainder_returns_cursor_of_last_item() -> None:
    """
    limit+1 件あれば limit 件に切り、最後の要素の日時が next_cursor
    @param なし
    @return None
    """

    rows = times(4)

    page = build_page(rows, 3, lambda t: t)

    assert page.items == rows[:3]
    assert page.next_cursor == rows[2]


def test_build_page_of_empty_rows() -> None:
    """
    空なら空のページで next_cursor は None
    @param なし
    @return None
    """

    page = build_page(list[datetime](), 3, lambda t: t)

    assert page.items == []
    assert page.next_cursor is None


def test_fetch_page_asks_one_extra_row_and_builds_cursor() -> None:
    """
    limit+1 件を要求し、余りがあれば next_cursor を付ける
    @param なし
    @return None
    """

    asked: list[PageQuery] = []
    rows = times(3)

    def fetch(query: PageQuery) -> list[datetime]:
        """
        要求された条件を記録して、先頭から limit 件を返す
        @param query: PageQuery 取得条件
        @return list[datetime]: 取得結果
        """

        asked.append(query)
        return rows[: query.limit]

    page = fetch_page(fetch, PageQuery(None, 2), lambda t: t)

    assert asked == [PageQuery(None, 3)]
    assert page.items == rows[:2]
    assert page.next_cursor == rows[1]


def test_fetch_page_clamps_limit_to_range() -> None:
    """
    limit が上限を超えたら上限に、0以下なら1に丸める
    @param なし
    @return None
    """

    asked: list[int] = []

    def fetch(query: PageQuery) -> list[datetime]:
        """
        要求された limit を記録して空を返す
        @param query: PageQuery 取得条件
        @return list[datetime]: 空
        """

        asked.append(query.limit)
        return []

    fetch_page(fetch, PageQuery(None, PAGE_LIMIT_MAX * 10), lambda t: t)
    fetch_page(fetch, PageQuery(None, 0), lambda t: t)

    assert asked == [PAGE_LIMIT_MAX + 1, 2]
