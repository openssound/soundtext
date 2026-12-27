"""I brani da 5 a 10 minuti, un genere ogni quattro (vedi tests/test_quick_long.py)."""
import pytest

from core.quicksong import GENRES
from tests.test_quick_long import five_to_nine_minutes, ten_minutes


@pytest.mark.parametrize("genre", GENRES[0::4])
def test_every_genre_reaches_ten_minutes(genre):
    ten_minutes(genre)


@pytest.mark.parametrize("genre", GENRES[0::4])
def test_five_to_nine_minutes_grow_and_never_run_over(genre):
    five_to_nine_minutes(genre)
