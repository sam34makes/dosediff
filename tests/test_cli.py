import json

from dosediff.cli import main


def test_files(tmp_path, capsys):
    a, b = tmp_path / "en.txt", tmp_path / "it.txt"
    a.write_text("Take 0.5 mg.", encoding="utf-8")
    b.write_text("Prenda 5 mg.", encoding="utf-8")
    assert main([str(a), str(b), "--to", "it"]) == 1
    assert "10-fold" in capsys.readouterr().out
    b.write_text("Prenda 0,5 mg.", encoding="utf-8")
    assert main([str(a), str(b), "--to", "it"]) == 0


def test_pairs_as_json(tmp_path, capsys):
    row = {
        "id": "x",
        "source": "Take 5 mL. Call 999.",
        "target": "۵ میلی‌گرم بخورید. با ۱۱۵ تماس بگیرید.",
        "source_lang": "en",
        "target_lang": "fa",
    }
    path = tmp_path / "pairs.jsonl"
    path.write_text(json.dumps(row, ensure_ascii=False) + "\n\n", encoding="utf-8")
    assert main(["--pairs", str(path), "--json", "--ignore", "999,115"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["id"] == "x"
    assert [f["kind"] for f in result["findings"]] == ["unit_changed"]
    assert result["findings"][0]["source"]["unit"] == "mL"


def test_invalid_input_exits_two(tmp_path, capsys):
    path = tmp_path / "pairs.jsonl"
    for text in ("{", "[]", '{"source": "x"}'):
        path.write_text(text, encoding="utf-8")
        assert main(["--pairs", str(path)]) == 2
    assert main([]) == 2
    assert main([str(tmp_path / "missing"), str(path), "--to", "it"]) == 2
    path.write_text("", encoding="utf-8")
    assert main(["--pairs", str(path), "--ignore", "abc"]) == 2
    captured = capsys.readouterr()
    assert captured.err.count("dosediff:") == 6
