from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from app.config import PAGE_LIMIT_MAX


@dataclass(frozen=True)
class PageQuery:
    """一覧取得の条件。cursor は直前のページの最後の created_at(無ければ先頭から)"""

    cursor: datetime | None
    limit: int


@dataclass(frozen=True)
class Page[T]:
    """一覧の1ページ分。next_cursor が None なら最後のページ"""

    items: list[T]
    next_cursor: datetime | None


def build_page[T](rows: list[T], limit: int, cursor_of: Callable[[T], datetime]) -> Page[T]:
    """
    limit+1 件取得した結果から、1ページ分と次のカーソルを作る
    @param rows: list[T] limit+1 件まで取得した結果(新しい順)
    @param limit: int 1ページの件数
    @param cursor_of: Callable 要素からカーソル(created_at)を取り出す関数
    @return Page[T]: 1ページ分。余りがあれば最後の要素の日時が next_cursor
    """

    if len(rows) <= limit:
        return Page(items=rows, next_cursor=None)
    items = rows[:limit]
    return Page(items=items, next_cursor=cursor_of(items[-1]))


def fetch_page[T](
    fetch: Callable[[PageQuery], list[T]],
    query: PageQuery,
    cursor_of: Callable[[T], datetime],
) -> Page[T]:
    """
    件数を上限に丸め、続きの有無を判定するため1件多く取得して、1ページ分を作る
    @param fetch: Callable 条件を受け取って一覧を返す関数(リポジトリの取得)
    @param query: PageQuery 呼び出し元から受け取った条件(limit は丸める前)
    @param cursor_of: Callable 要素からカーソル(created_at)を取り出す関数
    @return Page[T]: 1ページ分
    """

    limit = max(1, min(query.limit, PAGE_LIMIT_MAX))
    rows = fetch(PageQuery(cursor=query.cursor, limit=limit + 1))
    return build_page(rows, limit, cursor_of)
