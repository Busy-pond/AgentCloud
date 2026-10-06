import pytest
from pathlib import Path
from analyzer.structure_analyzer import StructureAnalyzer, IGNORED_DIRECTORIES

@pytest.fixture
def dummy_repo(tmp_path: Path):
    # Create valid files
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").touch()
    (tmp_path / "README.md").touch()
    
    # Create ignored directories and files inside them
    for ignored in IGNORED_DIRECTORIES:
        ignored_dir = tmp_path / ignored
        ignored_dir.mkdir()
        (ignored_dir / f"ignored_file_{ignored}.txt").touch()

    return tmp_path

def test_structure_analyzer_ignores_directories(dummy_repo: Path):
    analyzer = StructureAnalyzer(dummy_repo)
    result = analyzer.analyze()
    
    # Verify valid files and dirs are present
    assert "src" in result["directories"]
    assert str(Path("src") / "main.py") in result["files"]
    assert "README.md" in result["files"]
    
    # Verify ignored directories and their contents are not present
    for ignored in IGNORED_DIRECTORIES:
        assert ignored not in result["directories"]
        assert str(Path(ignored) / f"ignored_file_{ignored}.txt") not in result["files"]

def test_structure_analyzer_empty_repo(tmp_path: Path):
    analyzer = StructureAnalyzer(tmp_path)
    result = analyzer.analyze()
    
    assert result["directories"] == []
    assert result["files"] == []
