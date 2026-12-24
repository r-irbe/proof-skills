import json
from pathlib import Path
import zipfile

from graph.export_kuzu import check_public_archive
from graph.kuzu_federation import ArchiveFallbackConnection, FederatedKuzuEngine


def test_bundled_archive_exposes_only_the_release_ontology():
    root = Path(__file__).resolve().parents[1]
    archive = root / "kuzu/prover_knowledge.kz"
    check_public_archive(archive)
    connection = ArchiveFallbackConnection(archive)
    try:
        for table in ("Concept", "Concordance"):
            assert connection.execute(f"MATCH (n:{table}) RETURN count(n)").get_next()[0] > 0
        for table in ("Book", "Anchor", "Zettel", "StitchedText"):
            assert connection.execute(f"MATCH (n:{table}) RETURN count(n)").get_next() == [0]
    finally:
        connection.conn.close()


def test_stitched_text_archive_rows_are_loaded(tmp_path):
    archive = tmp_path / "prover.kz"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr(
            "StitchedText.csv",
            "id,book_id,title,file_path,byte_size\n"
            'sample,BOOK,"A stitched text, example",sample.md,42\n',
        )

    connection = ArchiveFallbackConnection(archive, tmp_path)
    try:
        rows = connection.conn.execute(
            "SELECT id, book_id, title, file_path, byte_size FROM StitchedText"
        ).fetchall()
        assert rows == [("sample", "BOOK", "A stitched text, example", "sample.md", 42)]
    finally:
        connection.conn.close()


def test_invalid_prover_archive_does_not_connect(tmp_path):
    (tmp_path / "invalid.kz").write_bytes(b"not a ZIP file")
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"databases": [{
        "id": "prover",
        "name": "Prover fixture",
        "path": "missing.kuzu",
        "archive_path": "invalid.kz",
    }]}), encoding="ascii")

    engine = FederatedKuzuEngine(config)
    status = engine.status_report()["databases"]["prover"]
    assert status["connected"] is False
    assert "Could not load prover archive" in status["error"]
