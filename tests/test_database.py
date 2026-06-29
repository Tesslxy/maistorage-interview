from app.database import MessageRepository


def test_messages_are_ordered_and_sessions_are_isolated(tmp_path):
    repository = MessageRepository(str(tmp_path / "chat.db"))
    repository.initialize()
    repository.save_exchange("one", "first question", "first answer")
    repository.save_exchange("two", "other question", "other answer")
    repository.save_exchange("one", "second question", "second answer")

    assert repository.get_history("one") == [
        {"role": "user", "content": "first question"},
        {"role": "assistant", "content": "first answer"},
        {"role": "user", "content": "second question"},
        {"role": "assistant", "content": "second answer"},
    ]
    assert repository.get_history("two") == [
        {"role": "user", "content": "other question"},
        {"role": "assistant", "content": "other answer"},
    ]


def test_history_limit_returns_latest_messages_in_chronological_order(tmp_path):
    repository = MessageRepository(str(tmp_path / "chat.db"))
    repository.initialize()
    for number in range(12):
        repository.save_exchange("default", f"q{number}", f"a{number}")

    history = repository.get_history("default", limit=20)

    assert len(history) == 20
    assert history[0]["content"] == "q2"
    assert history[-1]["content"] == "a11"
