from src.worker import sample_background_task


def test_sample_background_task():
    result = sample_background_task(3, 7)
    assert result == 10


def test_sample_background_task_zero():
    result = sample_background_task(0, 0)
    assert result == 0


def test_sample_background_task_negative():
    result = sample_background_task(-5, 5)
    assert result == 0
