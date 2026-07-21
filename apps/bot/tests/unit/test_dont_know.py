"""Tests for don't know feedback."""


from delivery.presenters.game import GamePresenter


def test_dont_know_feedback_shows_answer_and_repeat():
    text = GamePresenter.dont_know_feedback("заключение")

    assert "Не знаю" in text
    assert "заключение" in text
    assert "повтор" in text.lower()


def test_dont_know_feedback_without_schedule():
    text = GamePresenter.dont_know_feedback("hello", scheduled=False)

    assert "hello" in text
    assert "повтор" not in text.lower()
