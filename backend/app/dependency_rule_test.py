import ast
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent

# 層ごとに、importしてはいけない層(api → services → domain ← infra)
FORBIDDEN_IMPORTS = {
    "api": ["app.infra"],
    "domain": ["app.api", "app.services", "app.infra", "sqlalchemy", "fastapi"],
    "services": ["app.api", "app.infra"],
    "infra": ["app.api", "app.services"],
}


def collect_imports(path: Path) -> list[str]:
    """
    ファイルがimportしているモジュール名を集める
    @param path: Path 調べるPythonファイル
    @return list[str]: importしているモジュール名
    """

    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        if isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def find_violations(layer: str) -> list[str]:
    """
    層のファイルから、禁止されたimportを探す
    @param layer: str 層の名前(domain など)
    @return list[str]: 違反("ファイル: モジュール" の形)
    """

    violations: list[str] = []
    for path in (APP_DIR / layer).rglob("*.py"):
        # テストは部品を組み立てるため、どの層をimportしてもよい
        if path.name.endswith("_test.py"):
            continue
        for name in collect_imports(path):
            for forbidden in FORBIDDEN_IMPORTS[layer]:
                if name == forbidden or name.startswith(forbidden + "."):
                    violations.append(f"{path.name}: {name}")
    return violations


def test_domain_depends_on_nothing() -> None:
    """
    domain は他の層やフレームワークをimportしない
    @param なし
    @return None
    """

    assert find_violations("domain") == []


def test_services_do_not_import_infra_or_api() -> None:
    """
    services は infra と api をimportしない
    @param なし
    @return None
    """

    assert find_violations("services") == []


def test_infra_does_not_import_api_or_services() -> None:
    """
    infra は api と services をimportしない
    @param なし
    @return None
    """

    assert find_violations("infra") == []


def test_violation_is_detected(tmp_path: Path) -> None:
    """
    検査自体が違反を検出できる(検査が常に空を返す故障を防ぐ)
    @param tmp_path: Path 一時ディレクトリ
    @return None
    """

    sample = tmp_path / "bad.py"
    sample.write_text("from app.infra.database import Base\n", encoding="utf-8")

    assert "app.infra.database" in collect_imports(sample)


def test_api_does_not_import_infra() -> None:
    """
    api は infra をimportしない(組み立ては main.py で行う)
    @param なし
    @return None
    """

    assert find_violations("api") == []
