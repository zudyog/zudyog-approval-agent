import tools


def test_send_email_writes_to_the_outbox_file(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "OUTBOX", str(tmp_path / "outbox.txt"))
    assert tools.send_email("a@b.com", "Hi", "Hello") == "Email sent to a@b.com."
    assert "To: a@b.com" in (tmp_path / "outbox.txt").read_text()


def test_only_send_email_needs_approval():
    assert tools.NEEDS_APPROVAL == {"send_email"}
    assert tools.NEEDS_APPROVAL <= set(tools.AVAILABLE)


def test_weather_exact_name_only(monkeypatch):
    monkeypatch.setattr(tools, "fetch_json", lambda url, params: {"results": [{"name": "Genoa", "latitude": 1, "longitude": 1}]})
    assert tools.get_weather("Goa").startswith("No city found")


def test_weather_result(monkeypatch):
    def fake(url, params):
        if url == tools.GEOCODE_URL:
            return {"results": [{"name": "Pune", "admin1": "Maharashtra", "country": "India", "latitude": 18.5, "longitude": 73.8}]}
        return {"current": {"temperature_2m": 27.5}}
    monkeypatch.setattr(tools, "fetch_json", fake)
    assert tools.get_weather("Pune") == "Pune, Maharashtra, India: 27.5 C"
