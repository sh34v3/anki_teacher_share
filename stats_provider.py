from typing import List, Dict, Any, Tuple
from aqt import mw
# Import from 'anki.cards' instead of 'aqt.cards' for type hinting
from anki.cards import Card 

class DeckStatsProvider:
    """Handles data querying and aggregation logic for deck performance metrics."""
    
    @staticmethod
    def get_cards_for_deck(deck_id: int) -> List[Card]:
        """Fetches and returns all Card objects belonging to a specific deck."""
        if mw.col is None:
            return []
        # find_cards returns a list of integer card IDs
        card_ids = list(mw.col.find_cards(f"did:{deck_id}"))
        return [mw.col.get_card(cid) for cid in card_ids]

    @staticmethod
    def get_historical_metrics(deck_id: int) -> Tuple[float, Dict[int, float]]:
        """
        Queries the review logs to calculate average review time and button split percentages.
        Returns a tuple: (average_time_seconds, button_percentages_dict)
        """
        if mw.col is None:
            return 0.0, {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}

        # Anki button map in revlog: 1=Again, 2=Hard, 3=Good, 4=Easy
        logs = mw.col.db.all(
            "SELECT time, ease FROM revlog JOIN cards ON revlog.cid = cards.id WHERE cards.did = ?",
            deck_id
        )

        if not logs:
            return 0.0, {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}

        total_time_ms = sum(row[0] for row in logs)
        avg_time_sec = (total_time_ms / len(logs)) / 1000.0

        button_counts = {1: 0, 2: 0, 3: 0, 4: 0}
        for row in logs:
            button = row[1]
            if button in button_counts:
                button_counts[button] += 1

        total_answers = len(logs)
        percentages = {
            btn: (count / total_answers) * 100 
            for btn, count in button_counts.items()
        }

        return avg_time_sec, percentages