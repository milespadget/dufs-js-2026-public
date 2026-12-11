import pandas as pd

from trading.rounds.round_4.perturbed_bench import perturbed_bots

BOOK = pd.DataFrame(
    {
        "timestamp": [100, 100, 100],
        "product": ["BTC_SPOT", "option_001", "option_002"],
        "bid_price_1": [59998, 50, 0],
        "bid_price_2": [59996, 48, 0],
        "bid_price_3": [59994, 45, 0],
        "ask_price_1": [60002, 52, 0],
        "ask_price_2": [60004, 54, 0],
        "ask_price_3": [60006, 57, 0],
    }
)
# Bot file: bid = the Bot BUY (at the book's ask L3), ask = the Bot SELL (at the book's bid L3); option_002 not Live
BOTS = pd.DataFrame(
    {
        "bid_price_1": [60006, 57, 0],
        "bid_volume_1": [7, 68, 0],
        "ask_price_1": [59994, 45, 0],
        "ask_volume_1": [9, 70, 0],
        "product": ["BTC_SPOT", "option_001", "option_002"],
        "timestamp": [100, 100, 100],
    }
)


def test_option_bot_moves_to_the_opposite_level_and_nothing_else_changes():
    for reach, buy, sell in ((1, 52, 50), (2, 54, 48), (3, 57, 45)):
        got = perturbed_bots(BOTS, BOOK, reach)
        assert got["bid_price_1"].tolist() == [60006, buy, 0]
        assert got["ask_price_1"].tolist() == [59994, sell, 0]
        prices = ["bid_price_1", "ask_price_1"]
        assert got.drop(columns=prices).equals(BOTS.drop(columns=prices))


def test_random_reach_draws_a_book_level_per_side():
    many = pd.concat([BOTS.assign(timestamp=t) for t in range(100, 10_100, 100)], ignore_index=True)
    book = pd.concat([BOOK.assign(timestamp=t) for t in range(100, 10_100, 100)], ignore_index=True)
    got = perturbed_bots(many, book, None).query("product == 'option_001'")
    assert set(got["bid_price_1"]) == {52, 54, 57}
    assert set(got["ask_price_1"]) == {50, 48, 45}
